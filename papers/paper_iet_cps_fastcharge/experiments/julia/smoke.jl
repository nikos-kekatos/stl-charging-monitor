using ReachabilityAnalysis
@taylorize function rc!(du, u, p, t)
    q, vp, Rp, g, I = u
    du[1] = (100 / 3600) * I
    du[2] = (I * Rp - vp) * g
    du[3] = zero(Rp)
    du[4] = zero(g)
    du[5] = zero(I)
    return du
end
X0 = Hyperrectangle(low=[0.0, -0.02, 0.015, 1/41, 5.39], high=[0.2, 0.0, 0.03, 1/22, 5.41])
prob = @ivp(x' = rc!(x), dim: 5, x(0) ∈ X0)
@time sol = solve(prob, T=400.0, alg=TMJets(abstol=1e-10, orderT=6, orderQ=2))
@time sol = solve(prob, T=400.0, alg=TMJets(abstol=1e-10, orderT=6, orderQ=2))
B = overapproximate(sol[end], Hyperrectangle)
println(low(set(B)), " ", high(set(B)), " sets ", length(sol))
