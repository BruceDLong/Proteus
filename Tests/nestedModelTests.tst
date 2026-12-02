# Strict correspondence must check the meaning of each nested application.
nested/rigidEdges, six individual measurements, direct-edges({T {{0 0 0} {1 0 0} {0 1 0} {0 0 1}} {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 4}}})//:<READINGS> {1 1 1 2 2 2}, -, world, nestedShape.pr
nested/deformedEdges, six individual measurements, direct-edges({T {{0 0 0} {1 0 0} {0 1 0} {0 0 1}} {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 5}}})//:<REJECTED>, -, world, nestedShape.pr
nested/spec, nested model under repeated list spec, {#g(x)=**(%x +1) #f(x)={g(%x)} #r(x)={f(%x)| ...}}\nr(2)={{3} {2}}//:<REJECTED>\nr(2)={{3} {3}}//:<READINGS> {{3} {3}}, -, multi
nested/structured, nested application with a list result, {#g(x)={**(%x +1)} #f(x)={g(%x)}}\nf(2)={{2}}//:<REJECTED>\nf(2)={{3}}//:<READINGS> {{3}}, -, multi
nested/reorder, compare known and inferred arguments, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(a\,b)={%a %b f(%a)=f(%b) f(%b)={3}}}\nh(_\,_)//:<READINGS> {2 2 {3} {3}}, -, multi
nested/incompatible, disjoint numeric models, {#metre=_ #second=_ #g(x)=metre:(%x) #f(x)={g(%x)}}\nf(2)={second:2}//:<PARTIAL>, -, multi
nested/anchorFirst, observe before relating two calls, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(a\,b)={%a %b f(%b)={3} f(%a)=f(%b)}}\nh(_\,_)//:<READINGS> {2 2 {3} {3}}, -, multi
nested/freePair, two outputs with a free shared reading, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(_)=f(_)//:<PARTIAL>, -, multi
nested/conflictingPair, mutually inconsistent readings, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(a\,b)={f(%a)=f(%b) f(%b)={3} f(%a)={4}}}\nh(_\,_)//:<REJECTED>, -, multi
nested/forward, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(2)=f(1)//:<REJECTED>, -, multi
nested/reverse, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(1)=f(2)//:<REJECTED>, -, multi
nested/literal, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(2)={2}//:<REJECTED>, -, multi
nested/literalLeft, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\n{2}=f(2)//:<REJECTED>, -, multi
nested/compatible, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(2)={3}//:<READINGS> {3}, -, multi
nested/second, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x) g(%x)}}\nf(2)={3 2}//:<REJECTED>, -, multi
nested/inverse, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(x)={%x (f(%x)={3})}}\nh(_)//:<READINGS> {2 {3}}, -, multi
nested/inverseReverse, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(x)={%x ({3}=f(%x))}}\nh(_)//:<READINGS> {2 {3}}, -, multi
nested/source, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\n{_ (f(%prev)={3})}//:<READINGS> {2 {3}}, -, multi
nested/sharedConflict, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(x)={f(%x)={3} f(%x)={4}}}\nh(_)//:<REJECTED>, -, multi
nested/independent, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #h(x\,y)={%x %y f(%x)={3} f(%y)={4}}}\nh(_\,_)//:<READINGS> {2 3 {3} {4}}, -, multi
nested/separate, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\n{f(2) f(1)}//:<READINGS> {{3} {2}}, -, multi
nested/noninjective, nested model correspondence, {#g(x)=**(%x *0+0) #f(x)={g(%x)}}\nf(2)=f(1)//:<READINGS> {0}, -, multi
nested/scalarControl, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\ng(2)=g(1)//:<REJECTED>, -, multi
nested/directControl, nested model correspondence, {#f(x)={%x}}\nf(2)=f(1)//:<REJECTED>, -, multi
nested/selected, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)}}\nf(2)@[1]=2//:<REJECTED>, -, multi
nested/inlineControl, nested model correspondence, {#f(x)={**(%x +1)}}\nf(2)={2}//:<REJECTED>, -, multi
nested/deeper, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #outer(x)={{f(%x)}}}\nouter(2)={{{2}}}//:<REJECTED>, -, multi
nested/repeated, nested model correspondence, {#g(x)=**(%x +1) #f(x)={g(%x)} #r(x)={g(%x)| _ _}}\nr(2)={3 2}//:<REJECTED>, -, multi
nested/nonlinear, nested model correspondence, {#g(x)=(.affine %x %x 0) #f(x)={g(%x)}}\nf(_)={4}//:<PARTIAL>, -, multi
nested/square, nested model correspondence, {#g(x)=(.affine %x %x 0) #f(x)={g(%x)}}\nf(3/2)={9/4}//:<READINGS> {9/4}, -, multi
nested/fieldHistory, observe a projected source through a nested call, {#g(v)=(.affine %v 1 1) #f(v)={g(%v)}}\n#System=track:{T {x:_}| {x:1} {x:2}}\nf({T (%System.x)| ...}@[2])={2}//:<REJECTED>\nf({T (%System.x)| ...}@[2])={3}//:<READINGS> {3}, -, multi
nested/namedScalar, a bare scalar template still supplies its reading, {#seven=7 #f(x)={seven}}\nf(2)={2}//:<REJECTED>\nf(2)={7}//:<READINGS> {7}, -, multi
nested/lazy, demand a single member with an invalid sibling, {#g(x)=**(%x +1) #f(x)={g(%x) (.mod 8 0)}}\nf(2)@[1]//:<READINGS> 3, -, multi
nested/roles, distinct result roles, {#g(x)=**(%x +1) #j(x)=**(%x +2) #f(x)={g(%x) j(%x)}}\nf(1)=f(2)//:<REJECTED>\nf(1)={2 3}//:<READINGS> {2 3}, -, multi
nested/later, a fresh conflict preserves the source readings, {#g(x)=**(%x +1) #f(x)={g(%x) g(%x)}}\n#Samples=sample:{_ _}\nf(%Samples@[1])={3 3}//:<READINGS> {3 3}\nf(%Samples@[2])={10 10}//:<READINGS> {10 10}\nf(%Samples@[1])={4 4}//:<REJECTED>\n%Samples//:<READINGS> {2 9}, -, multi
nested/rigid, exact shape correspondence, body({T {{0 0 0} {1 0 0} {0 1 0} {0 0 1}} {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 4}}})//:<READINGS> {{T {{0 0 0} {1 0 0} {0 1 0} {0 0 1}} {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 4}}} {1 1 1 2 2 2}}, -, world, nestedShape.pr
nested/deformation, exact shape correspondence, body({T {{0 0 0} {1 0 0} {0 1 0} {0 0 1}} {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 5}}})//:<REJECTED>, -, world, nestedShape.pr
nested/deformationReverse, exact shape correspondence, body({T {{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 5}} {{0 0 0} {1 0 0} {0 1 0} {0 0 1}}})//:<REJECTED>, -, world, nestedShape.pr
nested/shapeReadings, exact shape correspondence, {shape({{0 0 0} {1 0 0} {0 1 0} {0 0 1}}) shape({{2 -1 3} {13/5 -1/5 3} {6/5 -2/5 3} {2 -1 5}})}//:<READINGS> {{1 1 1 2 2 2} {1 1 4 2 5 5}}, -, world, nestedShape.pr
