# E1 online (after the freeze, exploratory): at the C1 -> C2 switch of each cycle, can step 2 reach 3.6 V before 80 %?
# One-mode reachability (same model and verdict rules as e1_reach.jl) from the state enclosure at the switch.
# usage: julia --project=experiments/julia experiments/julia/e1_online.jl

using ReachabilityAnalysis, LazySets, JSON

const V_LIM = 3.5995
const END_MARGIN = 0.5
const END_FIX = get(ENV, "END_FIX", "1") == "1"  # default 1 since 2026-11-15
const I_TOL = parse(Float64, get(ENV, "I_TOL", "0.002"))
const TAG = get(ENV, "TAG", "_C")

@taylorize function rc!(du, u, p, t)
    q, vp, Rp, g, I = u
    du[1] = (100 / 3600) * I
    du[2] = (I * Rp - vp) * g
    du[3] = zero(Rp)
    du[4] = zero(g)
    du[5] = zero(I)
    return du
end

function uband(b, qlo, qhi, which)
    grid = b["qgrid"]; arr = b[which]
    i0 = max(1, Int(floor(qlo)) + 1); i1 = min(length(grid), Int(ceil(qhi)) + 1)
    return which == "U_hi" ? maximum(arr[i0:i1]) : minimum(arr[i0:i1])
end

function r0bounds(s, qlo, qhi)
    qs = min(s["q_switch"], 79.0)
    lin(a, b, q) = a + (b - a) * clamp((q - qs) / (80.0 - qs), 0.0, 1.0)
    return minimum(lin(s["R0s"][1], s["R0r"][1], q) for q in (qlo, qhi)),
           maximum(lin(s["R0s"][2], s["R0r"][2], q) for q in (qlo, qhi))
end

function run(s, b)
    I = s["I"]; q0 = s["q0"]; q1 = s["q1"]; g = (1 / s["tau"][2], 1 / s["tau"][1])
    X0 = Hyperrectangle(low=[q0, s["vp0"][1], s["Rp"][1], g[1], I - I_TOL],
                        high=[q0 + 0.05, s["vp0"][2], s["Rp"][2], g[2], I + I_TOL])
    T = (q1 - q0) / (100 / 3600 * (I - I_TOL)) + 1.0
    sol = solve(@ivp(x' = rc!(x), dim: 5, x(0) ∈ X0), T=T, alg=TMJets(abstol=1e-10, orderT=6, orderQ=2))
    qp = nothing; qu = nothing; tp = nothing
    for R in sol
        H = overapproximate(R, Hyperrectangle); l = low(set(H)); h = high(set(H))
        l[1] > q1 && continue
        qa, qb = l[1], min(h[1], q1)
        # END_FIX=1 (2026-11-15): a set that straddles q1 - END_MARGIN is tested for "possible" on its part before
        # that point; "unavoidable" keeps the old rule (whole set before the point), which stays sound.
        straddle = qb >= q1 - END_MARGIN
        if straddle
            (END_FIX && qa < q1 - END_MARGIN) || continue
            qbt = q1 - END_MARGIN
            r0lo, r0hi = r0bounds(s, qa, qbt)
            Vhi = uband(b, qa, qbt, "U_hi") + h[5] * r0hi + h[2]
            if Vhi >= V_LIM && qp === nothing
                qp = qa; tp = tstart(R)
            end
            continue
        end
        r0lo, r0hi = r0bounds(s, qa, qb)
        Vhi = uband(b, qa, qb, "U_hi") + h[5] * r0hi + h[2]
        Vlo = uband(b, qa, qb, "U_lo") + l[5] * r0lo + l[2]
        if Vhi >= V_LIM && qp === nothing
            qp = qa; tp = tstart(R)
        end
        if Vlo >= V_LIM && qu === nothing
            qu = qa
        end
    end
    v = qu !== nothing ? "unavoidable" : (qp !== nothing ? "possible" : "excluded")
    return Dict("verdict" => v, "q_possible" => qp, "q_unavoidable" => qu, "t_possible" => tp)
end

function main()
    root = joinpath(@__DIR__, "..", "..")
    J = JSON.parsefile(joinpath(root, "data/processed/ecm/online_problems$(TAG).json"))
    bands = J["bands"]; res = Any[]; t0 = time()
    for (i, s) in enumerate(J["problems"])
        r = run(s, bands[s["band"]])
        push!(res, merge(Dict(k => s[k] for k in ("batch", "cell", "cycle", "policy", "q0", "obs_vlim", "obs_q", "obs_vlim_prev")), r))
        i % 500 == 0 && println(i, " ", time() - t0)
    end
    open(joinpath(root, "data/processed/ecm/online_results$(TAG).json"), "w") do f
        JSON.print(f, Dict("seconds" => time() - t0, "i_tol" => I_TOL, "results" => res))
    end
    println("done ", length(res), " ", time() - t0)
end

main()
