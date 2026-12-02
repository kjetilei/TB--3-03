ld r7, [c02d] | ld r1, [e000] | ld r0, [200b]
mul r7, r7, #0.25 | ld r2, [e000] | ld r4, [200c] | st r0, [0366]
mad r1, r2, #0.5 | ld r3, [e000] | st r4, [0368] | ld r0, [4015]
max r2, r7, #0.0 | ld r4, [4015]
mad r1, r3, #0.5
min r3, r2, #1.0 | ld r2, [a090] | st r1, [0360]
mul r2, r2, #8.0 | st r3, [0364]
max r2, r2, #0.0
min r7, r3, #0.31249999534338718
min r2, r2, #1.0 | st r7, [0362]
addxy r7, r2, #-0.33333333333333331 | addxy r3, r2, #-0.66666666666666663
max r7, r7, -r7
min r1, r2, #0.33333333333333331
min r7, r7, #0.33333333333333331
max r3, r3, -r3
addxy r7, r7, #-0.33333333333333331 | addxy r1, r1, #-0.33333333333333331
min r3, r3, #0.33333333333333331
mac_p1w r0, r1, r0, r4, r7 | ld r4, [4015]
addxy r3, r3, #-0.33333333333333331
mul r4, r3, r4
max r2, r2, #0.66666666666666663
addxy r4, r4, r0 | ld r0, [4015]
addxy r2, r2, #-0.66666666666666663
mul r0, r2, r0
subxy r4, r4, r0 | ld r0, [4017]
st r4, [036a] | ld r4, [4017]
mac_p1w r1, r1, r0, r4, r7 | ld r0, [4017]
mul r7, r3, r0 | ld r3, [4017]
addxy r4, r7, r1 | mul r0, r2, r3 | ld r1, [0249] | ld r2, [036a]
subxy r7, r4, r0 | mad r2, r1, #-0.33333333333333331 | ld r3, [024b] | ld r4, [0368]
mad r7, r3, #-0.33333333333333331 | mad r1, r2, #0.56999999284744263 | ld r0, [0366]
mad r3, r7, #0.56999999284744263 | addxy r2, r4, r0 | ld r7, [0364] | st r1, [0248]
mac_p1wc3 r2, r7, r3, #0.64102566453832233, r2 | st r3, [024a]
mul r2, r2, #0.51999999642372075
ph_clamp r2, r3, -r2
mul r0, r2, r2
addxy r0, r0, #-3.0
mul r2, r2, r0
mul r0, r2, #-0.5 | mul r2, r7, r1
mul r0, r2, #0.51999999642372075 | st r0, [4014]
ph_clamp r7, r3, -r0
mul r2, r7, r7
addxy r0, r2, #-3.0
mul r2, r7, r0 | ld r0, [0362]
mul r7, r2, #-0.5
mac_p1wc3 r2, r0, r3, #0.4340277540635466, r4 | st r7, [4016] | ld r3, [0366]
mul r7, r2, #1.1520000629425056 | ld r2, [0360]
mul r7, r7, #2.0
mul r7, r2, #4.76837158203125e-07 | st r7, [200e]
mac_p1wc3 r4, r0, r1, #0.4340277540635466, r3
mul r0, r7, #1.8204443403835695
addxy r1, r4, r0
mul r3, r1, #2.3040001258850111
st r3, [200d]
