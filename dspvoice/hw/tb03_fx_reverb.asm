ld r1, [e000] | ld r0, [200b]
ld r2, [e000] | st r0, [0362]
mad r1, r2, #0.5 | ld r3, [e000]
ld r4, [e000]
sum8 r7, r1, r3, r4 | ld r2, [e000]
ld r1, [e000]
sum8 r3, r7, r2, r1 | ld r4, [e000]
ld r7, [e000]
sum8 r2, r3, r4, r7 | ld r1, [e000] | ld r7, [c02b] | ld r4, [200c]
addxy r3, r2, r1 | st r4, [0364]
max r2, r7, #0.0 | ld r7, [a090] | st r3, [0360] | ld r3, [401b]
mul r7, r7, #0.25
min r1, r2, #1.0
max r2, r7, #0.0 | st r1, [0366] | ld r1, [0259]
min r7, r2, #0.75000004470348625
addxy r2, r4, r0 | ld r4, [0257]
mad r3, r2, #-0.30000001192092896
mov r0, r3
mad r0, r2, #0.83333330021964314
mul r2, r0, #0.60000002384185791 | ld r0, [401d]
mad r0, r3, #-0.60000002384185791 | st r2, [401a]
mad r3, r0, #0.60000002384185791
mul r2, r3, #0.5 | ld r3, [401f]
mad r3, r0, #-0.60000002384185791 | mul r2, r2, #2.0
mad r0, r3, #0.60000002384185791 | st r2, [401c]
mul r2, r0, #0.5 | ld r0, [4021]
mad r0, r3, #-0.60000002384185791 | mul r2, r2, #2.0
mad r3, r0, #0.60000002384185791 | st r2, [401e] | st r0, [0368] | ld r0, [025b]
mul r2, r3, #0.5 | ld r3, [402d]
mul r2, r2, #2.0
st r2, [4020] | ld r2, [0255]
subxy r3, r2, r3
mad r2, r3, #0.2199999988079071 | ld r3, [4031]
subxy r3, r4, r3 | st r2, [0254]
mad r4, r3, #0.2199999988079071 | ld r3, [4035]
subxy r3, r1, r3 | st r4, [0256]
mad r1, r3, #0.2199999988079071 | ld r3, [4039]
subxy r3, r0, r3 | st r1, [0258] | st r1, [036e]
mad r0, r3, #0.2199999988079071 | addxy r3, r7, #1.7884617244174634
mul r7, r3, r2 | st r0, [025a] | st r0, [0370]
mul r7, r3, r4 | st r7, [036a]
mul r7, r3, r1 | mul r1, r3, r0 | st r7, [036c]
mac_p1w r0, r3, r2, r3, r4 | st r1, [0372] | st r7, [0374]
sum8 r0, r0, r7, r1 | ld r1, [0368]
mac_p1wc3 r2, r3, r2, #-0.5, r0
mov r7, r1
mad r7, r2, #0.99047611197646868
mul r2, r7, #0.17499999701976776
mul r2, r2, #2.0
mac_p1wc3 r7, r3, r4, #-0.5, r0 | st r2, [402a]
mov r2, r1
mad r2, r7, #0.99047611197646868 | ld r7, [036e]
mul r4, r2, #0.17499999701976776
mul r4, r4, #2.0
mac_p1wc3 r2, r3, r7, #-0.5, r0 | st r4, [402e]
mov r4, r1
mad r4, r2, #0.99047611197646868 | ld r2, [0370]
mul r7, r4, #0.17499999701976776
mac_p1wc3 r4, r3, r2, #-0.5, r0 | ld r3, [0374] | ld r2, [036a]
mul r7, r7, #2.0 | mad r1, r4, #0.99047611197646868 | ld r4, [0372]
mul r7, r1, #0.17499999701976776 | subxy r0, r3, r2 | st r7, [4032] | ld r1, [036c] | ld r3, [0366]
mul r7, r7, #2.0
subxy r7, r4, r1 | st r7, [4036] | ld r4, [0364]
mul r2, r3, r7 | mul r7, r3, r0
mad r4, r2, #0.2253333033720665 | ld r2, [0362]
mul r1, r4, #0.5 | mad r2, r7, #0.2253333033720665 | ld r4, [0360]
mul r1, r1, #2.0
mul r1, r4, #1.9073486328125e-06 | st r1, [200e]
mul r3, r1, #1.0485759973526001
addxy r0, r2, r3
st r0, [200d]
