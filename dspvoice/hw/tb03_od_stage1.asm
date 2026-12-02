ld r1, [c00f] | ld r0, [2004]
mul r1, r1, #0.5 | st r0, [0300] | ld r2, [c011]
min r7, r1, #1.0 | st r1, [0304] | ld r4, [c015]
max r7, r7, #0.0 | ld r3, [c013]
max r0, r7, #0.66666666666666674 | st r7, [0308]
addxy r0, r7, #-1.0 | addxy r1, r7, #-1.0666666669426141 | st r0, [0302]
mul r1, r0, r1 | mul r4, r4, #0.0625
addxy r1, r1, #0.044444444628409401 | mul r3, r3, #0.25
mul r0, r0, r1
max r1, r2, #0.0
min r2, r1, #1.0
addxy r1, r4, #-0.1875 | st r2, [030c]
max r4, r1, -r1
max r1, r3, #0.30000001192092896 | ld r3, [0304]
max r3, r3, #0.42500001192092896
addxy r1, r1, #-0.30000001192092896 | addxy r3, r3, #-0.42500001192092896
mul r1, r1, r3
mad r4, r1, #0.5
min r3, r4, #0.001953125
shl r1, r3, 9
addxy r4, r2, #-1.0 | st r1, [0304]
mul r3, r4, r1 | st r4, [0306] | ld r4, [0300]
subxy r1, r3, r2 | addxy r2, r0, #-0.11111111405455043 | st r3, [030a]
max r7, r4, #6.2500002968590707e-06
min r3, r4, #-6.2500002968590707e-06
addxy r7, r7, r3 | ld r3, [0205]
mov r4, r7
mad r4, r3, #-0.10000000000000001
mad r3, r4, #0.46029999852180481
mov r4, r7 | st r3, [0204]
mad r4, r3, #-0.10000000000000001 | addxy r3, r0, #-0.11530398628302403
min r1, r1, #1.0
mul r3, r3, r4 | st r1, [030e]
mac_p1wc3 r2, r2, r4, #-0.0061728396696972467, r7
addxy r4, r1, #-1.0 | ld r1, [030c]
mul r3, r4, r3 | st r4, [0310]
mac_p1wc3 r2, r1, r2, #-0.58888888888888891, r3 | ld r3, [030a]
mul r4, r3, r7
mad r2, r4, #0.074074076036366954 | ld r4, [0207]
mad r2, r4, #0.1580246955442495
mad r2, r4, #-0.42988220388341641
mul r4, r2, #-2.3262186500541877
shl r4, r2, 12 | st r4, [0206]
mul r4, r4, #-1.2923437021775164
ph_clamp r4, r3, -r4
mul r3, r4, r4
addxy r3, r3, #-3.0
mul r4, r4, r3
mad r7, r4, #-0.0037500001490116119
mul r3, r7, #11.851852293367742
ph_clamp r4, r3, -r3
mul r7, r4, r4
addxy r3, r7, #-3.0
mul r7, r4, r3 | mov r3, r2 | ld r4, [0209]
mad r3, r4, #0.0016792273589195954 | addxy r7, r0, #1.444444408203349 | st r7, [0312]
mul r7, r7, r3
shl r3, r7, 8
mul r7, r3, #-1.4292287326774114
ph_clamp r3, r3, -r7
mul r7, r3, r3
addxy r7, r7, #-3.0
mul r3, r3, r7
mad r4, r3, #-0.1953125
mul r7, r4, #1.1851852293367742
ph_clamp r3, r3, -r7
mul r4, r3, r3
addxy r7, r4, #-3.0
mul r4, r3, r7
mul r3, r4, #-0.28125 | mul r7, r4, #-3.1249998807907104
ph_clamp r3, r3, -r7 | st r3, [0208]
mul r4, r3, r3
addxy r7, r4, #-3.0
mul r4, r3, r7
shl r3, r2, 9
mul r7, r3, #-1.3784999921259768
ph_clamp r2, r3, -r7
mul r3, r2, r2
addxy r7, r3, #-3.0
mul r3, r2, r7 | addxy r2, r0, #-0.03436426029704915
mul r7, r2, r3
mul r0, r7, #39.285000352173988
ph_clamp r2, r3, -r0
mul r3, r2, r2
addxy r7, r3, #-3.0 | ld r3, [020b]
mul r0, r2, r7 | mov r2, r3 | ld r7, [020d]
mad r2, r0, #0.30000001192092896
mad r3, r2, #-0.13410000503063202
subxy r0, r7, r3 | st r3, [020a]
mad r7, r0, #0.0065199998207390308 | ld r0, [0308]
subxy r2, r7, r3 | addxy r7, r0, #-1.25 | st r7, [020c]
mul r3, r7, r2
mul r0, r3, #-26.666666825612367
ph_clamp r7, r3, -r0
mul r2, r7, r7
addxy r3, r2, #-3.0 | ld r2, [020f]
mul r0, r7, r3 | mov r7, r2
mad r7, r0, #0.30000001192092896 | mul r3, r1, r4 | ld r0, [0310]
mad r2, r7, #-0.13410000503063202 | ld r7, [0312]
mac_p1wc3 r4, r0, r7, #-0.13333333863152397, r3 | ld r0, [030a] | st r2, [020e]
mul r7, r0, r2 | ld r3, [0211]
mad r4, r7, #-0.44444444444444442 | ld r7, [0213]
mov r2, r4
mad r2, r3, #-0.22222222222222221
mad r3, r2, #0.0029429998830892146
mad r4, r3, #-0.22222222222222221 | st r3, [0210] | ld r3, [030e]
mov r2, r4
mad r2, r7, #-0.44444444444444442 | addxy r1, r3, #1.4078947923086871
mul r2, r2, r1 | mov r3, r4 | ld r1, [0215]
mad r7, r2, #0.17099999450147152
mov r2, r4 | st r7, [0212]
mad r2, r1, #-0.44444444444444442
mad r1, r2, #0.059287501964718103 | ld r2, [0217]
mad r3, r2, #-0.44444444444444442 | st r1, [0214]
mad r2, r3, #0.25717499479651451 | addxy r3, r0, #1.0
mad r4, r2, #-0.44444444444444442 | mul r2, r3, r7 | st r2, [0216] | ld r3, [030e] | ld r7, [030c]
mad r4, r1, #0.44444444444444442 | mad r7, r3, #-0.70370368244553172
mac_p1wc3 r1, r0, r4, #-0.88888888888888884, r2 | ld r0, [0306] | ld r4, [0304]
mac_p1wc3 r2, r0, r4, #-0.45000000794728595, r7 | ld r4, [0300]
addxy r3, r2, #-0.31666666269302368 | ld r2, [0302]
mul r0, r3, r1 | mov r7, r4
mad r7, r0, #-0.042187500628642738 | addxy r3, r2, #-1.0
mac_p1wc3 r1, r3, r7, #0.33333333333333331, r4
mul r0, r1, #6.0
st r0, [200b]
ld r0, [200b]
st r0, [200c]
