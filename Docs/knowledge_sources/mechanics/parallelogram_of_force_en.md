<!--
 Источник: https://en.wikipedia.org/wiki/Parallelogram_of_force
 Лицензия: CC BY-SA 4.0 (Wikipedia)
 Язык: en
 Тема: mechanics (Силы на твёрдое тело и вектор равнодействующей)
 Роль в задаче: параллелограмм сил
 Получено: 2026-12-21
 Назначение: исходный текст для извлечения узлов и рёбер графа знаний (GraphRAG).
-->

# Parallelogram of force

The parallelogram of forces is a method for solving (or visualizing) the results of applying two forces to an object.
When more than two forces are involved, the geometry is no longer a parallelogram, but the same principles apply to a polygon of forces.  
The resultant force due to the application of a number of forces can be found geometrically by drawing arrows for each force.
The parallelogram of forces is a graphical manifestation of the addition of vectors.


== Newton's proof ==


=== Preliminary: the parallelogram of velocity ===
Suppose a particle moves at a uniform rate along a line from A to B (Figure 2) in a given time (say, one second), while in the same time, the line AB moves uniformly from its position at AB to a position at DC, remaining parallel to its original orientation throughout. Accounting for both motions, the particle traces the line AC. Because a displacement in a given time is a measure of velocity, the length of AB is a measure of the particle's velocity along AB, the length of AD is a measure of the line's velocity along AD, and the length of AC is a measure of the particle's velocity along AC. The particle's motion is the same as if it had moved with a single velocity along AC.


=== Newton's proof of the parallelogram of force ===
Suppose two forces act on a particle at the origin (the "tails" of the vectors) of Figure 1. Let the lengths of the vectors F1 and F2 represent the velocities the two forces could produce in the particle by acting for a given time, and let the direction of each represent the direction in which they act. Each force acts independently and will produce its particular velocity whether the other force acts or not. At the end of the given time, the particle has both velocities. By the above proof, they are equivalent to a single velocity, Fnet. By Newton's second law, this vector is also a measure of the force which would produce that velocity, thus the two forces are equivalent to a single force.


== Bernoulli's proof for perpendicular vectors ==
We model forces as Euclidean vectors or members of ℝ2. Our first assumption is that the resultant of two forces is in fact another force, so that for any two forces 𝐅,𝐆∈ℝ2 there is another force 𝐅⊕𝐆∈ℝ2.
Our final assumption is that the resultant of two forces doesn't change when rotated. If R:ℝ2→ℝ2 is any rotation (any orthogonal map for the usual vector space structure of ℝ2 with det⁡R=1), then for all forces 𝐅,𝐆∈ℝ2
R(𝐅⊕𝐆)=R(𝐅)⊕R(𝐆)
Consider two perpendicular forces 𝐅1 of length a and 𝐅2 of length b, with x being the length of 𝐅1⊕𝐅2.
Let 𝐆1:=a2x2(𝐅1⊕𝐅2) and 𝐆2:=axR(𝐅2), where R is the rotation between 𝐅1 and 𝐅1⊕𝐅2, so 𝐆𝟏=axR(𝐅1). Under the invariance of the rotation, we get
𝐅1=xaR−1(𝐆1)=axR−1(𝐅1⊕𝐅2)=axR−1(𝐅1)⊕axR−1(𝐅2)=𝐆1⊕𝐆2
Similarly, consider two more forces 𝐇1:=−𝐆2 and 𝐇2:=b2x2(𝐅1⊕𝐅2). Let T be the rotation from 𝐅1 to 𝐇1: 𝐇1=bxT(𝐅1), which by inspection makes 𝐇2=bxT(𝐅2).
𝐅2=xbT−1(𝐇2)=bxT−1(𝐅1⊕𝐅2)=bxT−1(𝐅1)⊕bxT−1(𝐅2)=𝐇1⊕𝐇𝟐
Applying these two equations
𝐅1⊕𝐅2=(𝐆1⊕𝐆2)⊕(𝐇1⊕𝐇𝟐)=(𝐆1⊕𝐆2)⊕(−𝐆2⊕𝐇2)=𝐆1⊕𝐇2
Since 𝐆1 and 𝐇2 both lie along 𝐅1⊕𝐅2, their lengths are equal x=|𝐅1⊕𝐅2|=|𝐆1⊕𝐇2|=a2x+b2x
x=a2+b2
which implies that 𝐅1⊕𝐅2=a𝐞1⊕b𝐞2 has length a2+b2, which is the length of a𝐞1+b𝐞2. Thus for the case where 𝐅1 and 𝐅2 are perpendicular, 𝐅1⊕𝐅2=𝐅1+𝐅2. However, when combining our two sets of auxiliary forces we used the associativity of ⊕. Using this additional assumption, we will form an additional proof below.


== Algebraic proof of the parallelogram of force ==
We model forces as Euclidean vectors or members of ℝ2. Our first assumption is that the resultant of two forces is in fact another force, so that for any two forces 𝐅,𝐆∈ℝ2 there is another force 𝐅⊕𝐆∈ℝ2. We assume commutativity, as these are forces being applied concurrently, so the order shouldn't matter 𝐅⊕𝐆=𝐆⊕𝐅.
Consider the map
(a,b)=a𝐞1+b𝐞2↦a𝐞1⊕b𝐞2
If ⊕ is associative, then this map will be linear . Since it also sends 𝐞1 to 𝐞1 and 𝐞2 to 𝐞2, it must also be the identity map. Thus ⊕ must be equivalent to the normal vector addition operator.


== Controversy ==

The mathematical proof of the parallelogram of force is not generally accepted to be mathematically valid. Various proofs were developed (chiefly Duchayla's and Poisson's), and these also caused objections. The parallelogram of force was not questioned, but why it was true was. Today, the parallelogram of force is accepted as an empirical fact, non-reducible to Newton's first principles.
 


== See also ==
Newton's Mathematical Principles of Natural Philosophy, Axioms or Laws of Motion, Corollary I, at Wikisource
Vector (geometric)
Net force


== References ==
