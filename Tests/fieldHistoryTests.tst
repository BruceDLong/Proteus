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

# The state listSpec supplies the field role. Each whole or selected view
# refers to that subject's original field occurrences.
fieldHistory/projectX, changing persistent role, #System=track:{T {x:_ d:_}| {x:1 d:0} {x:3 d:2} {x:6 d:3}}\n{T (%System.x)| ...}//:<READINGS> {T 1 3 6}, -, multi
fieldHistory/projectD, second role over the same supports, #System=track:{T {x:_ d:_}| {x:1 d:0} {x:3 d:2} {x:6 d:3}}\n{T (%System.d)| ...}//:<READINGS> {T 0 2 3}, -, multi
fieldHistory/projectSelected, select through a field history, #System=track:{T {x:_ d:_}| {x:1 d:0} {x:3 d:%?} {x:6 d:3}}\n{T (%System.x)| ...}@[2]//:x:3, -, multi
fieldHistory/projectEmpty, empty represented history, #System=track:{T {x:_}| }\n{T (%System.x)| ...}//:<READINGS> {T }, -, multi
fieldHistory/projectSingleton, singleton, #System=track:{T {x:_}| {x:4}}\n{T (%System.x)| ...}//:<READINGS> {T 4}, -, multi
fieldHistory/projectOpen, known prefix of open history, #System=track:{T {x:_}| {x:4} ...}\n{T (%System.x)| ...}@[1]//:x:4, -, multi
fieldHistory/projectOpenWhole, open endpoint stays open, #System=track:{T {x:_}| {x:4} ...}\n{T (%System.x)| ...}//:<PARTIAL>, -, multi
fieldHistory/projectEmbedded, transparent temporal storage span, #System=track:{T {x:_}| {x:1} &{T {x:3} {x:6}}}\n{T (%System.x)| ...}//:<READINGS> {T 1 3 6}, -, multi
fieldHistory/projectStateSupport, selected state keeps its single support, {T {x:_ d:_}| {x:1 d:0} {x:3 d:2}}@[2].x^T, {T x:3}, norm
fieldHistory/projectModel, named state declaration, {#sample={x:_ d:_}}\n#System=track:{T sample| {x:1 d:0} {x:3 d:2}}\n{T (%System.x)| ...}//:<READINGS> {T 1 3}, -, multi
fieldHistory/projectNamed, ordinary named projection, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:_}| {x:1} {x:3}})//:<READINGS> {T 1 3}, -, multi
fieldHistory/projectUnproved, data alone, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:1 d:0} {x:3 d:2}})//:<UNSUPPORTED>, -, multi
fieldHistory/projectDuplicate, ambiguous role in the model, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:_ x:_}| {x:1 x:1}})//:<UNSUPPORTED>, -, multi
fieldHistory/projectNestedTime, field has its own timeline, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:{T _| ...}}| {x:{T 1 3}}})//:<UNSUPPORTED>, -, multi
fieldHistory/projectOptional, open shape cannot prove unique role, {#xs(h)={T (%h.x)| ...}}\nxs({T {d:_ ...}| {d:0 x:3}})//:<UNSUPPORTED>, -, multi
fieldHistory/projectRoleAbsent, selected role absent from material state, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:_}| {y:3}})//:<PARTIAL>, -, multi
fieldHistory/projectAlias, listSpec refers to another field list, #System=track:{T {x:_}| {x:4} {x:9}}\n{#xs(h)={T (%h.x)| ...}}\n#Locations=xs(%System)\n{T (%Locations)| ...}//:<READINGS> {T 4 9}, -, multi
fieldHistory/projectAliasCell, select through a linked listSpec, #System=track:{T {x:_}| {x:4} {x:9}}\n{#xs(h)={T (%h.x)| ...}}\n#Locations=xs(%System)\n{T (%Locations)| ...}@[2]//:x:9, -, multi
fieldHistory/projectStoredWrite, write a free role through a second listSpec, #System=track:{T {x:_}| {x:1} {x:%?}}\n{#xs(h)={T (%h.x)| ...}}\n#Locations=xs(%System)\n{T (%Locations)| ...}@[2]=3//:<READINGS> 3\n%System@[2].x//:<READINGS> 3\n%Locations@[2]=8//:<REJECTED>, -, multi
fieldHistory/projectSparse, bounded source with a model-supplied reading, {#far(h)={T (%h.x)| ...}@[1000000]}\nfar(*1000000+{T {x:7}| ...})//:<READINGS> 7, -, multi
fieldHistory/projectSymbolicName, name and read a symbolic field list, #System=track:{T {x:_}| {x:4} {x:9}}\n#Locations={T (%System.x)| ...}^T\n{T (%Locations)| ...}@[2]//:x:9, -, multi
fieldHistory/projectDistinctSubjects, equal fields on two subjects remain independent, #One=track:{T {x:_}| {x:1} {x:%?}}\n#Two=track:{T {x:_}| {x:1} {x:%?}}\n{T (%One.x)| ...}@[2]=7//:<READINGS> 7\n{T (%Two.x)| ...}@[2]=9//:<READINGS> 9\n%One@[2].x//:<READINGS> 7, -, multi
fieldHistory/projectSparseWrite, bounded composite write needs a represented field, {#setfar(h)={T (%h.x)| ...}@[1000000]=7}\nsetfar(*1000000+{T {x:7}| ...})//:<UNSUPPORTED>, -, multi
fieldHistory/projectUnnamed, source slot derives its role from the model, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:_ d:_}| {1 0} {3 2}})//:<READINGS> {T 1 3}, -, multi
fieldHistory/projectSlice, slice linked fields, #System=track:{T {x:_}| {x:1} {x:3} {x:6}}\n{T (%System.x)| ...}@[1:*2+{...}]//:<READINGS> {3 6}, -, multi
fieldHistory/projectSliceMember, selected inside field slice, #System=track:{T {x:_}| {x:1} {x:3} {x:6}}\n{T (%System.x)| ...}@[1:*2+{...}]@[2]//:<READINGS> 6, -, multi
fieldHistory/projectEndRelative, endpoint, #System=track:{T {x:_}| {x:1} {x:3} {x:6}}\n{T (%System.x)| ...}@[-1]//:x:6, -, multi
fieldHistory/projectSourceRecipe, occurrence recipe, {#xs(h)={T (%h.d)| ...}}\nxs({T {x:_ d:_}| {x:1 d:0} {x:3 d:%tprev.x}})//:<READINGS> {T 0 1}, -, multi
fieldHistory/projectSliceWrite, write through a slice to the original field, #System=track:{T {x:_}| {x:1} {x:3} {x:%?}}\n{T (%System.x)| ...}@[1:*2+{...}]@[2]=6//:<READINGS> 6\n%System@[3].x//:<READINGS> 6, -, multi
fieldHistory/projectObservations, rereading plain printed observations supplies no role, #System=track:{T {x:1 d:0} {x:3 d:2}}\n{T (%System.x)| ...}//:<UNSUPPORTED>, -, multi
fieldHistory/projectDuplicateData, duplicate same-named fields in a state, {#xs(h)={T (%h.x)| ...}}\nxs({T {x:_ d:_}| {x:1 x:2}})//:<UNSUPPORTED>, -, multi
