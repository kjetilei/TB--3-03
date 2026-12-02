ld r1, [e000] | ld r0, [200b]
ld r2, [e000] | st r0, [0366]
mad r1, r2, #0.5 | ld r3, [e000]
mad r1, r3, #0.5 | ld r4, [e000]
ld r7, [e000]
sum8 r2, r1, r4, r7 | ld r7, [c03e] | ld r3, [e000] | ld r4, [200c]
mul r7, r7, #0.25 | addxy r1, r2, r3 | st r4, [0368]
max r2, r7, #0.0 | ld r7, [0340] | st r1, [0360] | ld r1, [4015]
mul r7, r7, #8.0
min r3, r2, #1.0
max r2, r7, #0.0 | st r3, [0362]
min r7, r2, #1.0
min r2, r3, #0.45454544469344738 | ld r3, [024f] | st r7, [036a]
subxy r1, r3, r1 | st r2, [0364] | ld r2, [0251]
mad r3, r1, #0.18999999761581421 | ld r1, [4017]
subxy r1, r2, r1 | st r3, [024e] | st r3, [036c]
mad r2, r1, #0.18999999761581421 | addxy r1, r4, r0
addxy r0, r7, #0.28301889444849054 | st r2, [0250]
mac_p1wc3 r4, r0, r2, #0.94339627734110187, r1
mul r4, r4, #0.35333332479000035
ph_clamp r4, r3, -r4
mul r7, r4, r4
addxy r7, r7, #-3.0
mul r4, r4, r7
mul r7, r4, #-0.5 | mul r4, r0, r3
mul r7, r4, #0.35333332479000035 | st r7, [4014]
ph_clamp r0, r3, -r7
mul r4, r0, r0
addxy r7, r4, #-3.0
mul r4, r0, r7 | addxy r7, r3, r2 | ld r3, [0257]
mul r0, r4, #-0.5 | mad r1, r7, #0.69999998807907104 | ld r4, [401b]
st r0, [4016] | ld r0, [0253]
subxy r7, r0, r4 | ld r4, [401d]
mad r0, r7, #0.2199999988079071 | ld r7, [0255]
subxy r4, r7, r4 | st r0, [0252]
mad r7, r4, #0.2199999988079071 | ld r4, [401f]
subxy r4, r3, r4 | st r7, [0254]
mad r3, r4, #0.2199999988079071 | ld r4, [036a]
addxy r4, r4, #1.9333332008785724 | st r2, [036a] | st r3, [0256]
mul r2, r4, r0 | st r3, [0372]
mul r2, r4, r7 | st r2, [036e]
mul r2, r4, r3 | st r2, [0370]
mac_p1w r3, r4, r0, r4, r7
addxy r3, r3, r2
mac_p1wc3 r0, r4, r0, #-0.66666668653488159, r3
mad r0, r1, #0.66666665010982151
mul r0, r0, #0.15000000596046448
mul r0, r0, #2.0
mac_p1wc3 r0, r4, r7, #-0.66666668653488159, r3 | st r0, [401a]
mad r0, r1, #0.66666665010982151
mul r7, r0, #0.15000000596046448 | ld r0, [0372]
mul r7, r7, #2.0
mac_p1wc3 r7, r4, r0, #-0.66666668653488159, r3 | st r7, [401c] | ld r0, [0364]
mad r7, r1, #0.66666665010982151 | ld r3, [036a] | ld r1, [0368]
mul r4, r7, #0.15000000596046448
mul r4, r4, #2.0
mac_p1wc3 r7, r0, r3, #0.7836990651255803, r1 | st r4, [401e] | ld r4, [0370]
subxy r3, r2, r4 | ld r1, [0362]
mul r2, r1, r3
mad r7, r2, #0.15987461732010042 | ld r2, [036c]
mul r3, r7, #0.6379999954700466 | ld r7, [0366]
mul r3, r3, #2.0
mac_p1wc3 r3, r0, r2, #0.7836990651255803, r7 | st r3, [200e] | ld r0, [036e]
subxy r2, r4, r0 | ld r4, [0360]
mul r7, r1, r2 | mul r0, r4, #9.5367431640625e-07
mad r3, r7, #0.15987461732010042 | mul r1, r0, #1.6435360576767113
addxy r2, r3, r1
mul r7, r2, #1.2759999909400932
st r7, [200d]
