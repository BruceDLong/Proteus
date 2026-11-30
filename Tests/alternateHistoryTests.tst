# Exact readings and the fixed-length alternate history model.
inverse/shift, read solved argument, {#f(x)={%x **(%x +2)=5}}\nf(_)//:f(_):{3 5}, -, multi
inverse/sized, read solved argument, {#f(x)={%x **(%x +2)=5}}\nf(*10+_)//:f(*10+_):{*10+3 *10+5}, -, multi
inverse/subtract, read solved argument, {#f(x)={%x **(7 -(%x))=4}}\nf(_)//:f(_):{3 4}, -, multi
inverse/scale, read solved argument, {#f(x)={%x **(%x *3+0)=12}}\nf(_)//:f(_):{4 12}, -, multi
inverse/fraction, read solved argument, {#f(x)={%x **(%x +1/4)=3/4}}\nf(_)//:f(_):{0.5 3/4}, -, multi
inverse/divide, read solved argument, {#f(x)={%x **(%x /3+0)=1/2}}\nf(_)//:f(_):{1.5 1/2}, -, multi
inverse/structural, read solved argument, {#f(x)={%x ++(%x %x)=6}}\nf(*4+_)//:f(*4+_):{*4+3 *7+6}, -, multi
inverse/conflict, inconsistent shifts, {#f(x)={%x **(%x +2)=5 **(%x +3)=7}}\nf(_)//:<REJECTED>, -, multi
inverse/pair, coupled constraints, {#f(x\,y)={%x %y **(%x +(%y))=7 **(%y -(%x))=1}}\nf(_\,_)//:f(_\, _):{3 4 7 1}, -, multi
inverse/reversed, coupled constraints, {#f(x\,y)={%x %y **(%y -(%x))=1 **(%x +(%y))=7}}\nf(_\,_)//:f(_\, _):{3 4 1 7}, -, multi
inverse/free, coupled constraints, {#f(x\,y)={%x %y **(%x +(%y))=7}}\nf(_\,_)//:<PARTIAL>, -, multi
inverse/inconsistent, coupled constraints, {#f(x\,y)={%x %y **(%x +(%y))=7 **(%x +(%y))=8}}\nf(_\,_)//:<REJECTED>, -, multi
inverse/temporal, explicit temporal correspondence, {#f(x\,y)={(%y = %x)}}\nf({T 2 3 4}\,{T 2 3 4})//:f({T 2 3 4}\, {T 2 3 4}):{{T 2 3 4}}, -, multi
inverse/temporalMismatch, conflicting explicit state, {#f(x\,y)={(%y = %x)}}\nf({T 2 3 4}\,{T 2 3 5})//:<REJECTED>, -, multi
history/H01, forward variation, differences-five({T 1 3 6 10 15})//:<READINGS> {T 2 3 4 5}, -, world, alternateHistory.pr
history/H02, forward variation, differences-four(differences-five({T 1 3 6 10 15}))//:<READINGS> {T 1 1 1}, -, world, alternateHistory.pr
history/H03, coupled alternate histories, coupled-five({T 1 3 6 10 15}\,{T 2 3 4 5}\,{T 1 | _ _ _})//:<READINGS> {{T 1 3 6 10 15} {T 2 3 4 5} {T 1 1 1}}, -, world, alternateHistory.pr
history/H04, coupled alternate histories, coupled-five({T %? %? 6 %? %?}\,{T 2 3 4 5}\,{T %? %? %?})//:<READINGS> {{T 1 3 6 10 15} {T 2 3 4 5} {T 1 1 1}}, -, world, alternateHistory.pr
history/H05, coupled alternate histories, coupled-five({T 1 3 %? %? %?}\,{T %? %? %? %?}\,{T 1 | _ _ _})//:<READINGS> {{T 1 3 6 10 15} {T 2 3 4 5} {T 1 1 1}}, -, world, alternateHistory.pr
history/H06, coupled alternate histories, coupled-five({T %? 3 %? 10 %?}\,{T %? %? %? %?}\,{T 1 | _ _ _})//:<READINGS> {{T 1 3 6 10 15} {T 2 3 4 5} {T 1 1 1}}, -, world, alternateHistory.pr
history/H07, coupled alternate histories, coupled-five({T 1 %? %? %? %?}\,{T %? %? %? %?}\,{T 1 | _ _ _})//:<PARTIAL>, -, world, alternateHistory.pr
history/H08, coupled alternate histories, coupled-five({T 1 3 6 10 16}\,{T 2 3 4 5}\,{T 1 | _ _ _})//:<REJECTED>, -, world, alternateHistory.pr
history/H09, coupled alternate histories, coupled-five({T %? 3 %? 10 16}\,{T %? %? %? %?}\,{T 1 | _ _ _})//:<REJECTED>, -, world, alternateHistory.pr
history/H10, coupled alternate histories, coupled-five({T 1/4 3/4 %? %? %?}\,{T %? %? %? %?}\,{T 1/2 | _ _ _})//:<READINGS> {{T 1/4 3/4 7/4 13/4 21/4} {T 1/2 1 3/2 2} {T 1/2 1/2 1/2}}, -, world, alternateHistory.pr

inverse/literalLeft, inverse over literal input, **(_ +2)=5, <READINGS> 5, graph
inverse/literalRight, inverse over displacement, **(3 +_)=5, <READINGS> 5, graph
inverse/nested, forward a shared read, {#g(y)=%y #f(x)={g(%x) %x=3}}\nf(_)//:<READINGS> {3 3}, -, multi
inverse/nestedWrite, publish through a forwarded argument, {#g(y)=%y=3 #f(x)={%x g(%x) %x}}\nf(_)//:<READINGS> {3 3 3}, -, multi
inverse/consumer, earlier arithmetic reads the later solution, {#f(x)={**(%x +1) **(%x +2)=5}}\nf(_)//:<READINGS> {4 5}, -, multi
inverse/caller, publish into the caller, {#f(x)=**(%x +2)=5}\n{_ f(%prev)}//:<READINGS> {3 5}, -, multi
inverse/selected, publish into the selected source member, {#f(x)=**(%x +2)=5}\n{{_ 9} f(%prev@[1])}//:<READINGS> {{3 9} 5}, -, multi
inverse/field, read a computed scalar field, {#box(x)={reading:**(%x +1)}}\n**(box(3).reading +1)//:<READINGS> 5, -, multi
inverse/knownRadix, infer a digit with known radix, {#f(x)={%x **(3 %x)=14}}\nf(*4+_)//:<READINGS> {2 14}, -, multi
inverse/alias, explicit equality joins two arguments, {#f(x\,y)={%x %y (%x=%y) **(%y +1)=4}}\nf(_\,_)//:<READINGS> {3 3 3 4}, -, multi
inverse/instances, two simultaneous instances, {#f(x\,v)={%x **(%x +1)=%v}}\n{f(_\,5) f(_\,8)}//:<READINGS> {{4 5} {7 8}}, -, multi
inverse/bounds, excluded upper bound, {#f(x)={%x **(%x +2)=6}}\nf(*4+_)//:<REJECTED>, -, multi
inverse/redundant, two identical equations, {#f(x)={%x **(%x +2)=5 **(%x +2)=5}}\nf(_)//:<READINGS> {3 5 5}, -, multi
inverse/whole, jointly solved reading outside a whole domain, {#f(x\,y)={++(%x %y)=4 **(%y -(%x))=1}}\nf(_\,_)//:<REJECTED>, -, multi
