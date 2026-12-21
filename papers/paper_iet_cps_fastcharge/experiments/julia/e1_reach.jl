# E1 (after the freeze, exploratory): can a declared fast step reach the cycler limit (3.6 V) before its planned end?
#
# Hybrid automaton of the declared charge: mode k is a constant-current step at I_k from q = q0_k to q1_k
# (per cent of 1.1 Ah); the guard q >= q1_k switches to mode k + 1. State x = (q, vp, Rp, g, I) with
#   q' = 100 I / 3600,   vp' = (I Rp - vp) g,   Rp' = g' = I' = 0      (g = 1 / tau)
# and output V = U(q) + I R0(q) + vp, where U(q) is a set-valued voltage curve [U_lo, U_hi] (data band,
# leave-one-policy-out, ecm_band.py) and R0(q) is linear between the switch and rest values (intervals).
# Reach sets are computed with TMJets (ReachabilityAnalysis.jl); the guard crossing is enclosed by the hull of
# the reach sets whose q interval meets q1_k. V bounds are evaluated on the box hull of each reach set.
#
# Verdict per fast step (V_LIM = 3.5995 V, before q1_k - END_MARGIN):
#   excluded    : V_hi < V_LIM on every reach set
#   unavoidable : V_lo >= V_LIM on some reach set (every trajectory is above the limit at that time)
#   possible    : otherwise
# The guarantee holds for the model and its parameter and U-band assumptions, not for the cell itself.
#
# usage: julia --project=experiments/julia experiments/julia/e1_reach.jl [specs.json] [out.json]

using ReachabilityAnalysis, LazySets, JSON

const V_LIM = 3.5995
const END_MARGIN = 0.5
const END_FIX = get(ENV, "END_FIX", "1") == "1"  # default 1 since 2026-11-15
const I_TOL = parse(Float64, get(ENV, "I_TOL", "0.005"))

@taylorize function rc!(du, u, p, t)
    q, vp, Rp, g, I = u
    du[1] = (100 / 3600) * I
    du[2] = (I * Rp - vp) * g
    du[3] = zero(Rp)
    du[4] = zero(g)
    du[5] = zero(I)
    return du
end

function uband(spec, qlo, qhi, which)
    grid = spec["qgrid"]; arr = spec[which]
    i0 = max(1, Int(floor(qlo)) + 1); i1 = min(length(grid), Int(ceil(qhi)) + 1)
    vals = arr[i0:i1]
    return which == "U_hi" ? maximum(vals) : minimum(vals)
end

function r0bounds(spec, qlo, qhi)
    qs = min(spec["q_switch"], 79.0)
    lin(a, b, q) = a + (b - a) * clamp((q - qs) / (80.0 - qs), 0.0, 1.0)
    los = [lin(spec["R0s"][1], spec["R0r"][1], q) for q in (qlo, qhi)]
    his = [lin(spec["R0s"][2], spec["R0r"][2], q) for q in (qlo, qhi)]
    return minimum(los), maximum(his)
end

function run_cell(spec)
    Rp = spec["Rp"]; tau = spec["tau"]; g = (1 / tau[2], 1 / tau[1])
    box = nothing
    out = Any[]
    for (k, m) in enumerate(spec["modes"])
        I = m["I"]; q0 = m["q0"]; q1 = m["q1"]
        if k == 1
            X0 = Hyperrectangle(low=[0.0, spec["vp0"][1], Rp[1], g[1], I - I_TOL],
                                high=[0.2, spec["vp0"][2], Rp[2], g[2], I + I_TOL])
        else
            lo = low(box); hi = high(box)
            X0 = Hyperrectangle(low=[lo[1], lo[2], lo[3], lo[4], I - I_TOL], high=[hi[1], hi[2], hi[3], hi[4], I + I_TOL])
        end
        T = (q1 - low(X0)[1]) / (100 / 3600 * (I - I_TOL)) + 1.0
        prob = @ivp(x' = rc!(x), dim: 5, x(0) ∈ X0)
        sol = solve(prob, T=T, alg=TMJets(abstol=1e-10, orderT=6, orderQ=2))
        env = Any[]; verdict = "excluded"; q_possible = nothing; q_unavoid = nothing
        cross = Any[]
        for R in sol
            H = overapproximate(R, Hyperrectangle)
            l = low(set(H)); h = high(set(H))
            if h[1] >= q1 && l[1] <= q1
                push!(cross, set(H))
            end
            l[1] > q1 && continue
            qa, qb = l[1], min(h[1], q1)
            r0lo, r0hi = r0bounds(spec, qa, qb)
            Vhi = uband(spec, qa, qb, "U_hi") + h[5] * r0hi + h[2]
            Vlo = uband(spec, qa, qb, "U_lo") + l[5] * r0lo + l[2]
            push!(env, [qa, qb, Vlo, Vhi])
            if qb < q1 - END_MARGIN
                if Vhi >= V_LIM && q_possible === nothing
                    q_possible = qa
                end
                if Vlo >= V_LIM && q_unavoid === nothing
                    q_unavoid = qa
                end
            elseif END_FIX && qa < q1 - END_MARGIN && q_possible === nothing
                # END_FIX=1 (2026-11-15): test the part of a straddling set before q1 - END_MARGIN for "possible"
                qbt = q1 - END_MARGIN
                r0lo_t, r0hi_t = r0bounds(spec, qa, qbt)
                if uband(spec, qa, qbt, "U_hi") + h[5] * r0hi_t + h[2] >= V_LIM
                    q_possible = qa
                end
            end
        end
        verdict = q_unavoid !== nothing ? "unavoidable" : (q_possible !== nothing ? "possible" : "excluded")
        push!(out, Dict("step" => k, "I" => I, "q0" => q0, "q1" => q1, "verdict" => verdict,
                        "q_possible" => q_possible, "q_unavoidable" => q_unavoid, "sets" => length(sol),
                        "envelope" => env))
        if !isempty(cross)
            hl = reduce((a, b) -> [min.(a[1], b[1]), max.(a[2], b[2])], [[low(c), high(c)] for c in cross])
            box = Hyperrectangle(low=[q1, hl[1][2], hl[1][3], hl[1][4], hl[1][5]],
                                 high=[q1 + 0.05, hl[2][2], hl[2][3], hl[2][4], hl[2][5]])
        end
    end
    return out
end

function main()
    root = joinpath(@__DIR__, "..", "..")
    inp = length(ARGS) >= 1 ? ARGS[1] : joinpath(root, "data/processed/ecm/specs.json")
    outp = length(ARGS) >= 2 ? ARGS[2] : joinpath(root, "data/processed/ecm/e1_reach.json")
    specs = JSON.parsefile(inp)
    res = Any[]
    t0 = time()
    for s in specs
        r = run_cell(s)
        push!(res, Dict("batch" => s["batch"], "cell" => s["cell"], "policy" => s["policy"], "steps" => r))
        println(s["batch"], " ", s["cell"], " ", s["policy"], " ", [x["verdict"] for x in r])
    end
    open(outp, "w") do f
        JSON.print(f, Dict("v_lim" => V_LIM, "end_margin" => END_MARGIN, "i_tol" => I_TOL,
                           "seconds" => time() - t0, "cells" => res))
    end
end

main()
