ld r0, [c019]
addxy r7, r0, #-3.9441047978684907 | ld r2, [c01b]
mul r7, r7, r0 | ld r1, [c01a]
addxy r7, r7, #6.4297065229773667 | ld r3, [c00d]
mul r7, r7, r0 | ld r4, [c01c]
addxy r7, r7, #-5.6610544273138483
mul r7, r7, r0
addxy r7, r7, #2.9958771443603278
mul r7, r7, r0
addxy r7, r7, #-1.0504907519334816
mul r7, r7, r0
addxy r7, r7, #0.31445308018640644
mul r7, r7, r0
min r0, r7, #0.042069771928165592
max r7, r7, #0.042069771928165592
mad r7, r0, #0.17647059029773851 | addxy r0, r2, #-3.9441047978684907
mul r0, r0, r2 | st r7, [0300]
addxy r0, r0, #6.4297065229773667
mul r0, r0, r2
addxy r0, r0, #-5.6610544273138483
mul r0, r0, r2
addxy r0, r0, #2.9958771443603278
mul r0, r0, r2
addxy r0, r0, #-1.0504907519334816
mul r0, r0, r2
addxy r0, r0, #0.31445308018640644
mul r0, r0, r2
min r2, r0, #0.042069771928165592
max r0, r0, #0.042069771928165592
mad r0, r2, #0.17647059029773851
max r2, r1, #0.11764705926179886 | st r0, [0302]
min r1, r2, #1.0000000066256027
addxy r2, r1, #0.76470588810200513 | addxy r7, r1, #-0.11764705926179886 | st r1, [030a]
mul r2, r2, r7 | st r7, [030c]
addxy r2, r2, #3.3088234670323882
mul r0, r2, r7 | addxy r2, r1, #-3.3433845297165661 | st r2, [0304]
mul r2, r2, r7 | st r0, [030e]
addxy r2, r2, #4.2176634096927312
mul r2, r2, r7
addxy r2, r2, #-2.9492194943375147
mul r2, r2, r7
addxy r2, r2, #1.3873504772234564
mul r2, r2, r7
addxy r2, r2, #0.41539312632728637
mul r2, r2, r7
addxy r2, r1, #-1.0102971292241683 | st r2, [0306]
mul r2, r2, r7
addxy r2, r2, #0.33608108609141174
mul r2, r2, r7
addxy r2, r2, #0.84212680893043157
mul r2, r2, r7
min r2, r3, #0.5 | st r2, [0308]
max r2, r2, #0.0
min r2, r2, #0.5
max r3, r3, #0.5
mad r3, r2, #0.17647059029773851
min r2, r3, #0.97058822910678444
addxy r3, r2, #-0.4548229446805816
mul r2, r3, #6.9509902434534645 | addxy r3, r4, #-1.0
recipseed r0, r2
newton r0, r2
newton r0, r2
newton r0, r2
mul r7, r4, r3 | st r0, [0310]
mul r1, r7, #-0.78609001636505127
addxy r2, r1, #1.0
recipseed r0, r2
newton r0, r2
newton r0, r2
newton r0, r2
mul r3, r4, r0 | mul r1, r7, r0 | ld r2, [c02a] | ld r0, [a004]
st r2, [0312] | ld r2, [c010] | ld r4, [a005]
addxy r0, r0, r2 | st r3, [0314] | st r4, [0316] | ld r7, [a006]
mul r2, r0, #0.25 | st r1, [031c]
addxy r2, r2, #-0.6875
st r2, [0102] | ld r2, [0101]
subxy r3, r2, r4 | st r2, [031a]
max r4, r3, #0.0 | st r3, [0318] | ld r3, [0103]
mad r3, r0, #-0.25
mul r3, r3, #-1.0
addxy r3, r3, #-0.6875
max r3, r3, -r3
min r3, r3, #0.00025000000000000001
shl r3, r3, 11
mul r3, r2, r3 | ld r2, [0105]
mul r3, r3, #1.953125
max r2, r2, r3
addxy r3, r4, #-1.0
mul r3, r3, r2
mul r2, r3, #-1.0
st r2, [0104] | ld r2, [0107]
mov r1, r2
mad r1, r0, #-0.25
addxy r0, r1, #0.6875 | addxy r1, r3, #1.0012546152596229
mul r3, r0, r1
mad r2, r3, #-0.37690714001655579 | mov r3, #0.041666666666666664
addxy r0, r2, #-0.19234681129455566 | st r2, [0106] | st r2, [031e]
mul r1, r0, #0.17328679513998632 | mov r0, r3 | st r3, [0320]
ymacd r0, r1, #0.16666666666666666
ymacd r0, r1, #0.5
ymacd r0, r1, #1.0
ymacd r0, r1, #1.0
mul r1, r0, r0
mul r0, r1, r1
mul r1, r0, r0
mul r0, r1, r1
mul r1, r0, #0.0625 | ld r0, [0109]
st r1, [0108] | ld r1, [010b]
addxy r2, r1, #-0.63564372062683105
mul r4, r4, r2
subxy r2, r1, r4 | addxy r1, r7, #-0.5
shl r4, r1, 9
ph_clamp r7, r3, -r4
mul r1, r7, #256.0
ph_clamp r4, r3, -r1
mul r7, r4, #256.0 | ld r4, [0314]
ph_clamp r1, r3, -r7 | ld r7, [031c]
mac_p1wc3 r4, r4, r2, #0.043880780510631837, r7 | st r0, [031c] | ld r0, [030e]
mul r7, r4, #-1.0
mac_p1wc3 r7, r1, r7, #-1.0, r4
mul r4, r1, #0.5
addxy r1, r4, #0.5 | ld r4, [010d]
addxy r1, r0, #8.5869122622298164 | st r1, [0314] | st r4, [0324]
mul r3, r4, r1 | st r1, [0322] | ld r1, [0304] | ld r4, [030c]
mac_p1wc3 r1, r1, r4, #-0.61162079867453856, r3 | st r2, [030c] | st r7, [0304]
addxy r4, r7, #-0.025201613690634346 | st r1, [0326]
mul r3, r4, #205.44331583077371
ph_clamp r4, r3, -r3
mul r3, r4, #256.0
ph_clamp r4, r3, -r3
mul r3, r4, #256.0
ph_clamp r4, r3, -r3 | ld r3, [030a]
mov r2, r3 | mov r3, r7 | ld r7, [010f] | st r4, [0328]
mad r2, r0, #-0.13697887149073742 | mad r3, r1, #0.03198360002018804
addxy r1, r2, #1.3002450139585111
mul r1, r7, r1 | mov r4, #-0.1395019864
mad r3, r1, #-0.91397851677123709 | addxy r1, r7, #3.9062502384185938e-06
mul r1, r1, #249.99998474121094
log2split r0, r1
addxy r1, r1, #-1.0
ymacd r4, r1, #0.28764996570000001
ymacd r4, r1, #-0.3704863202
ymacd r4, r1, #0.48197936330000002
ymacd r4, r1, #-0.72111616040000004
ymacd r4, r1, #1.442674845
ymacd r4, r1, #-8.9313746070000001e-07
addxy r1, r4, r0
addxy r4, r7, #-0.00038671875563522917 | mad r3, r1, #-0.0037924828901769983
shl r0, r4, 8
mul r1, r0, #1.2333528908899412
ph_clamp r0, r3, -r1
mul r1, r0, #256.0
ph_clamp r0, r3, -r1
mul r1, r0, #256.0
ph_clamp r0, r3, -r1
addxy r1, r7, #0.00039453125600630301
mad r1, r0, r4
max r0, r1, #0.00152587890625
mul r4, r0, #8.0
recipseed r0, r4
newton r0, r4
newton r0, r4
newton r0, r4
mad r2, r0, #0.095781617425790125
mul r1, r2, #-0.22666666845480599 | addxy r2, r3, #-0.17533083699665242
addxy r4, r1, #-0.2947222054889484
recipseed r0, r4
newton r0, r4
newton r0, r4
newton r0, r4
mul r1, r2, r0
mad r7, r1, #-0.24799999594688416
shl r4, r7, 8
mul r3, r4, #1.2327649525108344
ph_clamp r2, r3, -r3
mul r0, r2, #256.0 | ld r2, [0328]
ph_clamp r1, r3, -r0
mul r4, r1, #256.0 | ld r1, [030e]
ph_clamp r3, r3, -r4
mad r7, r3, r7 | addxy r4, r1, #-4.2961395217596454
mad r7, r2, r7 | ld r2, [0326]
mul r0, r7, #0.25 | mul r3, r7, r4 | st r7, [0326] | ld r7, [0300]
mad r2, r3, #0.97859329246143789 | st r0, [010e] | ld r0, [0302]
addxy r1, r0, #-0.07444617271962567 | addxy r4, r0, #-0.042045206959417568 | st r2, [030e]
mul r3, r1, r4 | mov r2, r7 | st r4, [0328]
shl r1, r3, 9
addxy r3, r1, #6.8227746142948043 | mad r2, r0, #0.014253037641544527
mul r1, r3, r4 | addxy r3, r0, #1.8537503490096869
mul r3, r3, r4 | addxy r4, r7, #-0.042045206959417568
addxy r2, r2, #-0.15238606676769559
mac_p1wc3 r2, r4, r2, #-0.00056889527962590114, r3
mul r3, r2, #256.0
addxy r2, r3, #1.2923762548329025
mac_p1wc3 r3, r4, r2, #-0.034169767044548702, r1 | ld r1, [0328]
addxy r2, r0, #-0.074896678036166009 | addxy r3, r0, #-2.8740581240720551 | st r3, [032a]
mul r2, r2, r1 | mul r3, r3, r1
shl r2, r2, 9
addxy r2, r2, #7.2186524156600749
mov r2, r7 | st r2, [032c]
mad r2, r0, #-0.80109717817663639
addxy r2, r2, #-0.09022937077828215
mac_p1wc3 r2, r4, r2, #-0.02036343557433604, r3
mul r3, r2, #256.0
addxy r2, r3, #0.49610276220210342
mul r3, r4, r2 | ld r2, [032c]
mac_p1wc3 r2, r2, r1, #0.58040259850385001, r3
addxy r3, r0, #-0.056257894750990925 | addxy r2, r0, #-0.16820616246061218 | st r2, [032c]
mad r0, r7, #-0.030990184800145835 | mul r3, r3, r1
addxy r7, r0, #0.13358981281686044
mul r0, r4, r7
mac_p1wc3 r7, r2, r1, #0.66366168718514595, r0
addxy r2, r7, #0.010997763885866237
shl r3, r3, 9
mul r0, r4, r2 | addxy r3, r3, #5.2581480115492472 | ld r2, [032c]
shl r7, r0, 10
mac_p1wc3 r4, r3, r1, #-0.14110693904592533, r7 | ld r3, [030c] | ld r7, [032a]
addxy r0, r2, #0.072762869434744123 | ld r2, [030e]
mul r1, r0, r3 | mad r2, r4, #-0.40988732169690417 | ld r4, [0320]
mad r7, r1, #-0.15895952937073146
mad r7, r2, #-0.0024751537193294566
addxy r0, r7, #-0.043905449481145803 | st r7, [030e] | ld r7, [0322]
mul r1, r0, #5.1089321082698271 | mov r2, r4 | ld r4, [0318]
ymacd r2, r1, #0.16666666666666666
ymacd r2, r1, #0.5
ymacd r2, r1, #1.0
ymacd r2, r1, #1.0
mul r0, r2, r2
mul r1, r0, r0
mul r2, r1, r1
mul r0, r2, r2 | ld r2, [0324]
mul r1, r0, #0.015625 | addxy r0, r2, #-1.6349999904632568
mul r0, r7, r0 | st r1, [032a] | ld r1, [0326]
mul r1, r1, r7 | mul r0, r0, #0.03125
mul r7, r1, #0.015625 | ld r1, [0310]
mad r7, r0, #-0.31250001091393653 | addxy r0, r1, #-3.1762268543243408
mad r2, r7, #0.00082796116411489821 | ld r7, [0314]
mul r2, r7, r0 | addxy r0, r3, #-0.0019000387974560679 | st r2, [010c]
subxy r7, r2, r1
mul r2, r7, r0
mul r1, r2, #3.0517578125e-05
mul r7, r1, #-1.365333312626676 | ld r1, [0316]
addxy r0, r3, r7 | ld r3, [031a]
mul r2, r0, #-1.0 | subxy r7, r1, r3
mul r0, r7, r7 | mov r1, r3 | st r2, [010a] | ld r2, [0111]
mad r1, r0, r4 | mul r4, r2, #-1.0
mad r2, r0, r4 | mul r1, r7, #-1.0 | st r1, [0100]
addxy r4, r2, #-0.908203125 | mad r3, r0, r1
shl r7, r4, 8
mul r0, r7, #-1.1010752688172043
ph_clamp r1, r3, -r0 | ld r0, [0113]
mul r4, r1, #1.81640625 | subxy r1, r0, r3
ph_clamp r7, r3, -r4
addxy r4, r0, r3 | mul r0, r1, #-1.0
mul r1, r7, #-0.5 | mad r4, r7, r0
addxy r0, r1, #0.5 | mul r1, r4, #0.5
mad r2, r7, #0.001953125 | mad r3, r4, #-0.5 | st r1, [0112]
addxy r1, r2, #0.001953125 | ld r2, [0115]
mac_p1wc3 r7, r0, r3, #0.5, r4 | st r1, [0110] | ld r0, [0117]
subxy r1, r2, r7
mad r2, r1, #0.017211258411407471
subxy r3, r0, r2 | st r2, [0114]
shl r4, r3, 8
mul r1, r4, #1.0000017285376863
ph_clamp r2, r3, -r1
mul r4, r2, #256.0
ph_clamp r1, r3, -r4
mul r2, r1, #256.0
ph_clamp r4, r3, -r2
addxy r1, r4, #1.8671265869290117
mul r2, r3, r1
mad r0, r2, #0.0014601349830627441
addxy r4, r0, #-0.076400004327297211 | st r0, [0116]
shl r3, r4, 8
mul r1, r3, #1.092859512713688
ph_clamp r2, r3, -r1
mul r4, r2, #256.0
ph_clamp r3, r3, -r4 | ld r4, [0119]
mul r1, r3, #256.0 | mad r4, r7, #0.00066666665952652693
ph_clamp r2, r3, -r1
addxy r3, r2, #1.0 | addxy r2, r0, #-0.1664000004529953
mul r1, r4, r3
max r4, r2, -r2
mul r7, r1, #0.5
min r3, r4, #0.089999993133545439 | st r7, [0118]
addxy r7, r3, #-0.37106891532239705
mul r2, r7, r3
addxy r4, r2, #0.053573376138245421
mul r7, r4, r3
addxy r2, r7, #-0.0033753275107976429
mul r4, r2, r3
shl r7, r4, 11
addxy r2, r7, #0.029501982215725486
mul r4, r2, r3
addxy r7, r4, #0.022970725017850344
mul r2, r7, r3
mul r4, r2, #256.0
addxy r7, r4, #-0.3547036932092672
max r2, r0, #0.1664000004529953
mac_p1wc3 r4, r7, r3, #0.70944451369179717, r2 | ld r7, [0304]
addxy r3, r7, #-0.15319935146299962
max r2, r3, -r3
max r0, r4, #0.11070218236002984
min r4, r2, #0.18043851456690371
addxy r3, r4, #-0.7439458776777339
mul r2, r3, r4
addxy r3, r2, #0.21533892950914818
mul r2, r3, r4
addxy r3, r2, #-0.027200458190920321
mul r2, r3, r4
addxy r3, r2, #0.00023273854345563726
mul r2, r3, r4
shl r3, r2, 12
addxy r2, r3, #1.4881219852749485
mul r3, r2, r4
addxy r2, r3, #-0.17996014813624772
max r3, r7, #0.15319935146299962
mac_p1wc3 r7, r2, r4, #0.35993913292326674, r3
mul r2, r7, #0.83796771189030872
addxy r4, r2, #0.96005719780343657
recipseed r2, r4
newton r2, r4
newton r2, r4
newton r2, r4
addxy r3, r7, #-0.047666278341989533 | ld r4, [011b]
mac_p1wc3 r7, r3, r2, #-0.3608352033824595, r4 | ld r3, [011d]
mad r4, r7, #0.04101595372551111 | ld r7, [011f]
subxy r2, r3, r4 | st r4, [011a]
mad r3, r2, #0.014800000004470348 | mul r2, r1, #0.00067968748044222593
subxy r4, r7, r3 | addxy r3, r2, #0.86599999666213989 | st r3, [011c]
mad r7, r4, #0.014800000004470348 | mul r4, r1, r3 | ld r1, [0320]
mul r2, r4, #-0.00033845077175778578 | st r7, [011e]
ymacd r1, r2, #0.16666666666666666
ymacd r1, r2, #0.5
ymacd r1, r2, #1.0
ymacd r1, r2, #1.0
mul r3, r1, r1
mul r4, r3, r3 | addxy r3, r0, #-0.11070218236002984 | ld r0, [031c]
mul r2, r4, r4
mul r1, r2, r2 | ld r2, [0121]
mad r2, r0, #0.03125 | mul r4, r1, r3
floor r1, r2
subxy r3, r1, r2 | mad r7, r4, #0.64994865363683141
mov r4, r3 | st r7, [0320] | st r3, [0120]
mad r4, r0, #-0.03125 | st r3, [0318]
shl r1, r4, 8
mul r2, r1, #-1.0000035762914763
ph_clamp r4, r3, -r2
mul r1, r4, #256.0
ph_clamp r2, r3, -r1
mul r4, r2, #256.0 | mov r2, r3
mad r2, r0, #0.03125
ph_clamp r1, r3, -r4
addxy r4, r2, #-1.0 | st r1, [031c]
mul r2, r4, #256.0
ph_clamp r4, r3, -r2
mul r2, r4, #256.0
ph_clamp r4, r3, -r2
mul r2, r4, #256.0
ph_clamp r4, r3, -r2
addxy r2, r1, #-1.0 | addxy r7, r4, #1.0
mul r2, r2, r7
max r7, r1, r4 | st r2, [0304]
max r4, r0, #0.00390625
mul r0, r4, #16.0 | addxy r4, r3, #-1.0
recipseed r1, r0
newton r1, r0
newton r1, r0
newton r1, r0
mul r2, r4, r1
shl r0, r2, 9
mul r4, r0, r0
sum8 r2, r4, r0, r0
mul r4, r3, r1 | addxy r2, r2, #1.0
shl r0, r4, 9 | ld r4, [0304]
mul r1, r0, r0 | mad r7, r4, #0.5
mul r4, r4, #-0.25 | mad r0, r1, #-0.5 | ld r1, [031c]
mul r4, r4, r2 | mov r2, r0
mad r2, r4, #-0.5 | mad r0, r4, #0.5
addxy r4, r2, #-0.5 | addxy r2, r0, #-0.5 | ld r0, [0312]
subxy r7, r1, r7 | mad r2, r1, r4
addxy r1, r0, #-0.5 | st r2, [031c]
shl r4, r1, 9
mul r0, r4, #-1.0
ph_clamp r1, r3, -r0
mul r4, r1, #256.0
ph_clamp r0, r3, -r4
mul r1, r0, #256.0 | addxy r0, r7, #-2.0
ph_clamp r4, r3, -r1
addxy r1, r4, #1.0
mul r7, r0, r1 | addxy r1, r4, #-1.0
mul r4, r0, r1 | ld r0, [031e]
max r1, r0, #-0.5 | st r7, [031e] | st r4, [0312]
min r0, r1, #0.625
addxy r7, r0, #-0.31070192743124014 | addxy r2, r0, #-0.17358764467936175 | st r0, [031a]
mul r7, r7, r0 | addxy r1, r0, #-0.37355072888614421
mul r2, r2, r0 | addxy r7, r7, #-0.11984813303915984
mul r1, r1, r0 | addxy r2, r2, #-1.2885318270753134 | st r7, [0310]
mul r4, r7, r0 | addxy r1, r1, #0.95991499821776138
mul r2, r2, r0 | mul r1, r1, r0 | st r4, [0304]
mac_p1wc3 r4, r7, r0, #-0.3926708838192996, r2 | st r1, [030c]
addxy r4, r4, #5.785213452198918 | addxy r0, r1, #-2.600770665862878
mul r4, r4, r0
mul r0, r4, #0.03125 | mov r4, r3
mad r0, r1, #-0.11506528613849211 | mad r4, r1, #-0.19443328678607941
addxy r0, r4, #-0.50932360930591836 | addxy r3, r4, #-0.47932361159473652 | st r0, [0316]
shl r0, r0, 8
mul r0, r0, #1.5502325749069836 | mul r1, r4, #-1.0
shl r3, r3, 8
ph_clamp r0, r3, -r0
mul r3, r3, #-1.6258457399746296 | mul r0, r0, #256.0
ph_clamp r3, r3, -r3
ph_clamp r0, r3, -r0
mul r3, r3, #256.0 | mul r0, r0, #256.0
ph_clamp r3, r3, -r3
ph_clamp r0, r3, -r0
addxy r1, r1, #0.50932360930591836 | addxy r7, r4, #-0.44932361388355468
mul r3, r3, #256.0 | mad r7, r0, r1 | ld r1, [0310]
ph_clamp r3, r3, -r3
mul r0, r7, #-1.0
mad r7, r3, r0 | ld r3, [031a]
mac_p1wc3 r0, r1, r3, #0.3926708838192996, r2
addxy r1, r0, #0.27163283907334351 | addxy r3, r4, #-0.49432361125946039 | ld r4, [030c]
mul r0, r1, r3 | mul r1, r4, #-0.38886657357215881 | st r2, [030c] | ld r4, [0304]
addxy r3, r1, #1.0113527774810793
recipseed r1, r3
newton r1, r3
newton r1, r3
newton r1, r3
mac_p1wc3 r2, r0, r1, #-0.5, r4
mul r3, r7, r7 | addxy r0, r7, #-0.17999998626709088
mul r1, r3, r0 | addxy r7, r2, #-0.59368928371012852 | ld r0, [0316]
shl r4, r1, 10 | ld r1, [030c]
mul r3, r7, r4 | addxy r2, r1, #-2.3320948052983832 | ld r7, [031c] | ld r1, [031e]
mad r0, r3, #0.72665086614039742 | mul r4, r2, r7 | ld r2, [0312] | ld r3, [0318]
mad r0, r4, #0.063111442089923364 | subxy r4, r1, r2
mad r3, r7, #-0.5 | mul r7, r4, #0.03125
mov r2, r0 | st r7, [031e] | ld r7, [0129]
mad r2, r3, #0.55628540636878021
addxy r3, r2, #0.021115717663718614 | mul r2, r1, #-0.25
mul r1, r2, r3 | ld r3, [032a]
subxy r2, r1, r0 | st r4, [032a] | ld r4, [0127]
min r1, r3, #0.27616931779644704 | st r2, [0318] | ld r2, [012d] | st r4, [0304]
mul r0, r1, r1 | st r2, [031c] | ld r2, [012f]
addxy r3, r0, #0.94159870366116261 | st r2, [030c] | ld r2, [0131]
mul r0, r1, r3 | ld r1, [0123] | ld r3, [0125] | st r2, [0316]
addxy r2, r1, r3 | st r1, [031a] | st r0, [0312] | ld r0, [012b]
subxy r2, r4, r2 | st r0, [0324] | st r3, [0302]
mul r4, r2, #0.59429971639367807 | st r2, [0310]
ph_clamp r4, r3, -r4
mul r1, r4, r4 | st r4, [0314]
addxy r1, r1, #-3.000000178813945
mul r2, r4, r1 | mov r4, r7 | st r1, [0322]
mad r4, r2, #-0.66666662693023682 | st r2, [032c]
subxy r4, r0, r4 | ld r0, [0306]
addxy r0, r0, #-0.001167226155054565 | st r7, [0306] | ld r7, [0318] | st r4, [0328]
mac_p1wc3 r1, r0, r4, #-0.21401099560973624, r7 | st r0, [0326]
addxy r1, r1, #-0.064044592590301194
mul r0, r1, r1
addxy r7, r0, #0.38069760585552892
mul r1, r1, r7 | addxy r7, r0, #0.042299733983947652
mul r0, r7, #19.946933952828051
recipseed r2, r0
newton r2, r0
newton r2, r0
newton r2, r0
mul r7, r1, r2 | ld r0, [030c] | ld r1, [031c]
subxy r2, r0, r1 | mul r4, r7, #-18.664890631889769
mul r7, r2, #2.0
ph_clamp r3, r3, -r4
ph_clamp r4, r3, -r7 | st r3, [032e]
mul r2, r4, r4
addxy r7, r2, #-3.2155340120450568
mul r2, r2, r7
addxy r7, r2, #9.7087378528410504
mul r2, r4, r7 | mov r4, r0 | ld r7, [0316]
mad r4, r7, #-0.5
mul r4, r4, #2.0
ph_clamp r4, r3, -r4
mul r0, r4, r4
addxy r1, r0, #-3.2155340120450568
mul r0, r0, r1
addxy r1, r0, #9.7087378528410504
mul r0, r4, r1 | mov r4, r7 | ld r1, [0302]
mad r4, r1, #-0.5 | st r0, [0300]
ph_clamp r4, r3, -r4
mul r7, r4, r4
addxy r0, r7, #-3.2155340120450568
mul r7, r7, r0
addxy r0, r7, #9.7087378528410504
mul r7, r4, r0 | mul r4, r1, #0.5
ph_clamp r0, r3, -r4
mul r4, r0, r0
addxy r1, r4, #-3.2155340120450568
mul r4, r4, r1
addxy r1, r4, #9.7087378528410504
mul r4, r0, r1 | mov r0, r3 | ld r1, [0312] | ld r3, [031c]
mad r0, r2, #-0.10300000011920929 | st r4, [0330]
mul r0, r1, r0 | mov r4, r3 | ld r3, [030c]
mad r4, r0, #0.79314515577602507 | ld r0, [0300]
subxy r2, r0, r2 | st r4, [0332]
mul r2, r1, r2 | mov r4, r3
mad r4, r2, #0.044560336019352102 | subxy r2, r7, r0
mul r0, r1, r2 | ld r2, [0316]
mov r3, r2
mad r3, r0, #0.089120672038704205 | ld r0, [0330]
subxy r0, r0, r7
mul r7, r1, r0 | ld r0, [0302]
mov r2, r0
mad r2, r7, #0.17824134407740841 | ld r7, [0332]
subxy r7, r4, r7 | mad r4, r3, #-0.5
mul r7, r7, #2.0 | mad r3, r2, #-0.5
ph_clamp r7, r3, -r7
mul r0, r7, r7
addxy r1, r0, #-3.2155340120450568
mul r0, r0, r1
addxy r1, r0, #9.7087378528410504
mul r0, r7, r1 | mul r7, r4, #2.0
ph_clamp r1, r3, -r7
mul r4, r1, r1
addxy r7, r4, #-3.2155340120450568
mul r4, r4, r7
addxy r7, r4, #9.7087378528410504
mul r4, r1, r7
ph_clamp r1, r3, -r3
mul r7, r1, r1
addxy r3, r7, #-3.2155340120450568
mul r7, r7, r3
addxy r3, r7, #9.7087378528410504
mul r7, r1, r3 | mul r1, r2, #0.5
ph_clamp r3, r3, -r1
mul r2, r3, r3
addxy r1, r2, #-3.2155340120450568
mul r2, r2, r1
addxy r1, r2, #9.7087378528410504
mul r2, r3, r1 | ld r3, [032e] | ld r1, [0312]
mad r3, r0, #-0.10300000011920929 | subxy r0, r4, r0 | st r2, [032e] | ld r2, [031c]
mac_p1wc3 r3, r1, r3, #0.63040163122574022, r2 | ld r2, [030c]
mul r0, r1, r0 | mov r3, r2 | st r3, [0332]
mad r3, r0, #0.089120672038704205 | subxy r0, r7, r4
mul r4, r1, r0 | ld r0, [0316] | st r3, [0300]
mov r2, r0
mad r2, r4, #0.17824134407740841 | ld r4, [032e]
subxy r4, r4, r7 | st r2, [0330]
mul r7, r1, r4 | ld r4, [0302] | ld r1, [0310]
mov r0, r4
mad r0, r7, #0.35648268815481682
mov r7, r0
mad r7, r1, #0.99781394004821777
subxy r1, r4, r7
mul r7, r1, #0.59429971639367807 | st r1, [0310]
ph_clamp r7, r3, -r7
mul r4, r7, r7 | st r7, [032e]
addxy r4, r4, #-3.000000178813945
mul r1, r7, r4 | ld r7, [0328]
mad r7, r1, #-0.66670759770472254 | st r1, [0328] | ld r1, [032c]
mad r7, r1, #0.66670759770472254 | st r4, [032c] | ld r1, [0326] | ld r4, [0318]
mac_p1wc3 r1, r1, r7, #-0.21402414790487803, r4 | st r7, [0318] | st r0, [0326]
addxy r4, r1, #-0.064048528525375861
mul r1, r4, r4
addxy r7, r1, #0.38074439972342983
mul r4, r4, r7 | addxy r7, r1, #0.042304933302603306
mul r1, r7, #19.944482454675761
recipseed r2, r1
newton r2, r1
newton r2, r1
newton r2, r1
mul r7, r4, r2 | ld r1, [0332] | ld r2, [0300]
mov r4, r1 | mul r0, r7, #-18.661449836997484
mad r4, r2, #-0.63040163122574022
mul r7, r4, #3.1725806231041003
ph_clamp r3, r3, -r0
ph_clamp r0, r3, -r7 | st r3, [0336]
mul r4, r0, r0
addxy r7, r4, #-3.2155340120450568
mul r4, r4, r7
addxy r7, r4, #9.7087378528410504
mul r4, r0, r7 | mov r0, r2 | ld r7, [0330]
mad r0, r7, #-0.5
mul r0, r0, #2.0
ph_clamp r0, r3, -r0
mul r2, r0, r0
addxy r1, r2, #-3.2155340120450568
mul r2, r2, r1
addxy r1, r2, #9.7087378528410504
mul r2, r0, r1 | mov r0, r7 | ld r1, [0326]
mad r0, r1, #-0.5 | st r2, [0334]
ph_clamp r0, r3, -r0
mul r7, r0, r0
addxy r2, r7, #-3.2155340120450568
mul r7, r7, r2
addxy r2, r7, #9.7087378528410504
mul r7, r0, r2 | mul r0, r1, #0.5
ph_clamp r2, r3, -r0
mul r0, r2, r2
addxy r1, r0, #-3.2155340120450568
mul r0, r0, r1
addxy r1, r0, #9.7087378528410504
mul r0, r2, r1 | mov r2, r3 | ld r1, [0312] | ld r3, [0332]
mad r2, r4, #-0.10300000011920929 | st r0, [0338]
mul r2, r1, r2 | mov r0, r3 | ld r3, [0300]
mad r0, r2, #0.5 | ld r2, [0334]
subxy r4, r2, r4 | st r0, [033a]
mul r4, r1, r4 | mov r0, r3
mad r0, r4, #0.044560336019352102 | subxy r4, r7, r2
mul r2, r1, r4 | ld r4, [0330]
mov r3, r4
mad r3, r2, #0.089120672038704205 | ld r2, [0338]
subxy r2, r2, r7
mul r7, r1, r2 | ld r2, [0326]
mov r4, r2
mad r4, r7, #0.17824134407740841 | ld r7, [033a]
mad r7, r0, #-0.63040163122574022 | mad r0, r3, #-0.5
mul r7, r7, #3.1725806231041003 | mad r3, r4, #-0.5
ph_clamp r7, r3, -r7
mul r2, r7, r7
addxy r1, r2, #-3.2155340120450568
mul r2, r2, r1
addxy r1, r2, #9.7087378528410504
mul r2, r7, r1 | mul r7, r0, #2.0
ph_clamp r1, r3, -r7
mul r0, r1, r1
addxy r7, r0, #-3.2155340120450568
mul r0, r0, r7
addxy r7, r0, #9.7087378528410504
mul r0, r1, r7
ph_clamp r1, r3, -r3
mul r7, r1, r1
addxy r3, r7, #-3.2155340120450568
mul r7, r7, r3
addxy r3, r7, #9.7087378528410504
mul r7, r1, r3 | mul r1, r4, #0.5
ph_clamp r3, r3, -r1
mul r4, r3, r3
addxy r1, r4, #-3.2155340120450568
mul r4, r4, r1
addxy r1, r4, #9.7087378528410504
mul r4, r3, r1 | ld r3, [0336] | ld r1, [0312]
mad r3, r2, #-0.10300000011920929 | st r4, [0336] | ld r4, [0332]
mul r3, r1, r3
addxy r3, r3, r4 | subxy r4, r0, r2
mul r2, r1, r4 | ld r4, [0300]
mad r4, r2, #0.089120672038704205 | subxy r2, r7, r0
mul r0, r1, r2 | ld r2, [0330]
mad r2, r0, #0.17824134407740841 | ld r0, [0336] | st r3, [0330] | ld r3, [032e]
subxy r0, r0, r7 | st r2, [0312] | st r4, [0336] | ld r2, [0322]
mul r7, r1, r0 | ld r1, [0326] | ld r4, [032c]
mov r0, r1
mad r0, r7, #0.35648268815481682 | ld r7, [0314]
mac_p1w r7, r7, r2, r3, r4 | ld r2, [031a] | ld r3, [0310]
mov r4, r2
mad r4, r3, #-0.99781394004821777
mul r3, r4, #-1.0 | ld r4, [031e]
mac_p1wc3 r3, r4, r3, #0.125, r2 | ld r2, [032a]
mul r3, r3, #8.0 | mul r2, r2, #0.25
st r3, [0122] | ld r3, [0302]
subxy r0, r3, r0
mac_p1wc3 r0, r4, r0, #0.125, r3
mul r3, r0, #8.0 | ld r0, [0304]
subxy r3, r0, r1 | st r3, [0124]
mac_p1wc3 r1, r4, r3, #0.125, r0 | ld r0, [0306]
mul r3, r1, #8.0 | mov r1, r0
st r3, [0126] | ld r3, [0318]
mad r1, r3, #-0.99987709899886923
mul r3, r2, r1
subxy r1, r3, r0 | ld r3, [0324]
mov r0, r3 | st r1, [0128] | ld r1, [0328]
mad r0, r1, #0.66666662693023682
mul r1, r2, r0
subxy r0, r1, r3 | ld r1, [031c] | ld r3, [0330]
mad r3, r1, #-0.63040163122574022 | st r0, [012a]
mac_p1wc3 r0, r4, r3, #0.078800203903217528, r1 | ld r1, [030c]
mul r3, r0, #12.690322492416401 | ld r0, [0336]
subxy r3, r1, r0 | st r3, [012c]
mac_p1wc3 r0, r4, r3, #0.125, r1 | ld r1, [0316]
mul r3, r0, #8.0 | ld r0, [0312]
subxy r3, r1, r0 | st r3, [012e]
mac_p1wc3 r0, r4, r3, #0.125, r1 | ld r1, [030e]
mul r3, r0, #8.0
min r0, r1, #0.044625410994339657 | st r3, [0130]
max r3, r0, #-0.0033723228171226582 | ld r0, [030a]
addxy r1, r3, #0.035370812819455283 | st r7, [030a]
min r3, r0, #0.38235294978202028
max r0, r0, #0.73529411189799487
min r0, r0, #1.0000000024182163
mad r0, r3, #0.66000000000000003 | ld r3, [0133]
mac_p1wc3 r4, r1, r7, #-0.53043501241809798, r3 | ld r7, [0135]
mad r4, r7, #0.26521750620904899 | addxy r0, r0, #-81.399336879552592
mul r0, r0, r4
mul r4, r0, #0.03125 | mov r0, r3
mad r0, r4, #-0.74581795901351899
mul r0, r2, r0
subxy r0, r0, r3 | ld r3, [030a]
mac_p1wc3 r0, r1, r3, #0.26521750620904899, r7 | st r0, [0132]
mac_p1wc3 r1, r2, r0, #-0.26521750620904899, r7 | ld r2, [0308] | ld r7, [0320]
addxy r0, r2, #0.59025964867594838 | mul r3, r1, #-3.7704901697242521
mul r1, r7, r0 | st r3, [0134]
mul r3, r1, r4
mul r2, r3, #-1.0
addxy r7, r2, #0.30830541875589335
max r0, r7, -r7
min r1, r0, #0.15839624701077465
addxy r4, r1, #-0.65306586726304128
mul r2, r4, r1
addxy r7, r2, #0.16594105164771197
mul r0, r7, r1
addxy r4, r0, #-0.018400225789374232
mul r2, r4, r1
mul r7, r2, #256.0
addxy r0, r7, #0.03538106114095322
mul r4, r0, r1
addxy r2, r4, #0.048483813402298036
mul r7, r2, r1
addxy r0, r7, #-0.0051469532592650609
mul r4, r0, r1
shl r2, r4, 10 | min r7, r3, #0.30830541875589335
mad r7, r2, #-0.094863052419982052
addxy r0, r7, #-0.018233315008354567
shl r1, r0, 9
mul r4, r1, #-1.6217753619173902
ph_clamp r3, r3, -r4
mul r2, r3, #256.0
ph_clamp r1, r3, -r2
mul r4, r1, #256.0 | ld r1, [031e]
ph_clamp r3, r3, -r4
addxy r2, r3, #1.0 | mul r3, r7, #-0.12590525631241273
mul r4, r1, r2 | addxy r1, r3, #1.0022956701995518
recipseed r2, r1
newton r2, r1
newton r2, r1
newton r2, r1
mul r3, r0, r2 | mul r0, r4, #4.0
subxy r1, r7, r3
addxy r2, r1, #0.018233315008354567
mul r3, r0, r2
addxy r4, r7, r3
mul r1, r4, #-0.46571408045964285
addxy r0, r1, #0.0084915115328468519 | ld r1, [0109]
mul r1, r1, #6.818181875 | st r0, [a100] | ld r0, [0107]
mul r0, r0, #4.0 | st r1, [a101]
addxy r0, r0, #2.75 | st r1, [a102]
st r0, [a000]
st r1, [a103]
