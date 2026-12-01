# Whole histories explicitly demand their members. A selected reading can leave
# unrelated variation recipes symbolic. No persistent-field projection is used.
fieldHistory/namedDifference, compare two readings of x, {#x=_ #d=_}\n{T {x:1 d:0} {x:3 d:**(%prev -(%tprev.x))} {x:6 d:**(%prev -(%tprev.x))}}//:<READINGS> {T {1 0} {3 2} {6 3}}, -, multi
fieldHistory/namedSelected, read the last calculated field, {#x=_ #d=_}\n{T {x:1 d:0} {x:3 d:**(%prev -(%tprev.x))} {x:6 d:**(%prev -(%tprev.x))}}@[3].d//:d:3, -, multi
fieldHistory/previous, read previous named occurrence, {T {x:1 d:0} {x:3 d:2} {x:6 d:%tprev.d}}@[3].d, d:2, norm
fieldHistory/previousWhole, full request for the same model, {T {x:1 d:0} {x:3 d:2} {x:6 d:%tprev.d}}, <READINGS> {T {1 0} {3 2} {6 2}}, norm
fieldHistory/next, read next named occurrence, {T {x:1 d:%tnext.d} {x:3 d:2}}@[1].d, d:2, norm
fieldHistory/nested, nested field in a neighboring state, {T {part:{x:2}} {part:{x:%tprev.part.x}}}@[2].part.x, x:2, norm
fieldHistory/isolation, equal field names in distinct histories, {{T {x:1} {x:%tprev.x}} {T {x:4} {x:%tprev.x}}}, <READINGS> {{T {1} {1}} {T {4} {4}}}, norm
fieldHistory/repeated, repeated recipe with original occurrence context, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 _} {6 _} {10 _}}}, <READINGS> {T {1 0} {T {3 2} {6 3} {10 4}}}, norm
fieldHistory/repeatedSelected, read one difference from its enclosing spec, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 _} {6 _} {10 _}}}@[4]@[2], <READINGS> 4, norm
fieldHistory/repeatedConflict, supplied zero conflicts with the recipe, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 0} {6 0} {10 0}}}, <REJECTED>, norm
fieldHistory/inverse, chain observed displacements, {T {1 0} {%? (**(%prev -(%tprev@[1])) = 2)} {%? (**(%prev -(%tprev@[1])) = 3)}}, <READINGS> {T {1 0} {3 2} {6 3}}, norm
fieldHistory/inverseSelected, demand the last location, {T {1 0} {%? (**(%prev -(%tprev@[1])) = 2)} {%? (**(%prev -(%tprev@[1])) = 3)}}@[3]@[1], <READINGS> 6, norm
fieldHistory/middleAnchor, infer earlier and later readings, {T {%? 0} {3 (**(%prev -(%tprev@[1])) = 2)} {%? (**(%prev -(%tprev@[1])) = 3)}}, <READINGS> {T {1 0} {3 2} {6 3}}, norm
fieldHistory/fraction, exact fractional observations, {T {1/4 0} {%? (**(%prev -(%tprev@[1]))=1/2)} {%? (**(%prev -(%tprev@[1]))=3/4)}}, <READINGS> {T {1/4 0} {3/4 1/2} {3/2 3/4}}, norm
fieldHistory/free, insufficient evidence for a chosen reading, {T {%? 0} {%? (**(%prev -(%tprev@[1]))=2)}}@[2]@[1], <PARTIAL>, norm
fieldHistory/selectedConflict, check an observed difference on a selected known location, {T {1 0} {3 (**(%prev -(%tprev@[1]))=5)}}@[2]@[1], <REJECTED>, norm
fieldHistory/lazy, select one field with an unresolved sibling, {T {x:1 d:0} {x:3 d:2} {x:6 d:%?}}@[3].x, x:6, norm
fieldHistory/earlierSelected, demand a location before its anchor, {T {%? 0} {%? (**(%prev -(%tprev@[1]))=2)} {6 (**(%prev -(%tprev@[1]))=3)}}@[1]@[1], <READINGS> 1, norm
fieldHistory/futureConflict, a required observation is in the next record, {T {1 0} {3 (**(%prev -(%tprev@[1]))=5)}}@[1]@[1], <REJECTED>, norm
fieldHistory/futureReference, an earlier observation refers to the next state, {T {3 (**(%tnext@[1] -(%prev))=2)} {%? 0}}@[2]@[1], <READINGS> 5, norm
fieldHistory/knownWithFreeSiblings, free sibling fields, {T {%? 0 0} {3 (**(%prev +(%next) +(%tprev@[1]))=7) %?}}@[2]@[1], <READINGS> 3, norm
fieldHistory/wholeWithFreeSiblings, whole history, {T {%? 0 0} {3 (**(%prev +(%next) +(%tprev@[1]))=7) %?}}, <PARTIAL>, norm
fieldHistory/freeSelectedSibling, free target, {T {%? 0 0} {3 (**(%prev +(%next) +(%tprev@[1]))=7) %?}}@[1]@[1], <PARTIAL>, norm
fieldHistory/namedConflict, a supplied observation conflicts with a named relationship, {#x=_ #d=_}\n{T {x:1 d:0} {x:3 d:(**(%prev -(%tprev.x))=7)}}//:<REJECTED>, -, multi
fieldHistory/ordinaryModel, named arithmetic works outside temporal navigation, {#step(x\,y)={location:(%x) derivative:**(%x -(%y))}}\nstep(6\,3).derivative//:derivative:3, -, multi
fieldHistory/freeBoundedSiblings, free bounded side conditions still need proof, {T {*3+_ 0 0} {3 (**(%prev +(%next) +(%tprev@[1]))=7) *5+_}}@[2]@[1], <PARTIAL>, norm
fieldHistory/selectedRecipeConflict, selected known field cannot bypass listSpec, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 0} {6 0} {10 0}}}@[4]@[2], <REJECTED>, norm
fieldHistory/repeatedInverse, shared recipe constrained by observed differences, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {%? 2} {%? 3}}}, <READINGS> {T {1 0} {T {3 2} {6 3}}}, norm
fieldHistory/repeatedInverseSelected, select the location under an observed shared recipe, {T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {%? 2} {%? 3}}}@[3]@[1], <READINGS> 6, norm
