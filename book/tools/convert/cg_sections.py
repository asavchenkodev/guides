"""Hand transcriptions of the Camera Geometry sections whose math the PDF text layer lost.

Each entry replaces a section body (everything after its h3). {{f-N}} keeps the converter's figure with that id.
"""

S = {}

S['s-2-1'] = r'''
<p>A point in the world can be written down in several coordinate systems, and every step of the camera pipeline moves it from one to the next (Figure 3).</p>
<ul>
<li><b>Vehicle frame.</b> Fixed to the car body. Automotive convention (ISO 8855, identical to the older DIN 70000) is <i>x forward, y left, z up</i>, right-handed. The origin is OEM-specific: the centre of the rear axle projected to the ground is common, the front axle or the front bumper are also used.</li>
<li><b>Camera frame.</b> Fixed to the camera, origin at the projection centre. Computer-vision convention (OpenCV) is <i>x right, y down, z along the viewing direction</i>. Note that this is a different "up" and "forward" than the vehicle frame.</li>
<li><b>Normalised image coordinates.</b> Unitless coordinates on an imaginary image plane one unit in front of the camera, before the lens model and the pixel grid are applied.</li>
<li><b>Pixel coordinates</b> \((u, v)\). Origin at the top-left corner, \(u\) to the right, \(v\) downwards, measured in pixels.</li>
</ul>
{{f-3}}
<p>The full chain from a point on the road to a pixel is:</p>
<div class="eq">\[ \underbrace{\mathbf{X}_v}_{\text{vehicle, m}} \xrightarrow{\;R,\,\mathbf{t}\;} \underbrace{\mathbf{X}_c}_{\text{camera, m}}
\xrightarrow{\text{projection}} \underbrace{(x_n, y_n)}_{\text{normalised}} \xrightarrow{\text{distortion}} \underbrace{(x_d, y_d)}_{\text{distorted}}
\xrightarrow{\;K\;} \underbrace{(u, v)}_{\text{pixels}} \]</div>
<p>The first arrow is the extrinsic calibration; the remaining three are the intrinsic calibration. For fisheye lenses the projection and distortion steps are usually combined into one function (Chapter 4).</p>
<div class="box pitfall"><span class="box-title">PITFALL: CONVENTIONS</span><p>Typical mismatches between teams or suppliers: the sign of pitch (is "positive" looking down or up?), the order of Euler rotations, degrees vs radians, rotation from vehicle-to-camera vs camera-to-vehicle, translation given as camera position \(\mathbf{C}\) vs as \(\mathbf{t}\) (see below), whether pixel \((0, 0)\) is the <i>centre</i> or the <i>corner</i> of the first pixel (a 0.5 px shift), and whether the image was mirrored or rotated by the sensor readout. Each of these produces a system that "almost works". Write the conventions into the interface specification — with a numerical example — before writing code.</p></div>
'''

S['s-2-2'] = r'''
<p>A camera's pose on the vehicle has six degrees of freedom: a position \(\mathbf{C} = (C_x, C_y, C_z)\) and an orientation, usually expressed as three angles <b>yaw</b> (rotation about the vertical axis, where the camera points horizontally), <b>pitch</b> (how far it looks down) and <b>roll</b> (rotation about its own viewing axis, which tilts the horizon). Transforming a vehicle point into camera coordinates is a rotation plus a translation:</p>
<div class="eq">\[ \mathbf{X}_c = R\,(\mathbf{X}_v - \mathbf{C}) = R\,\mathbf{X}_v + \mathbf{t}, \qquad \mathbf{t} = -R\,\mathbf{C} \]</div>
<p>Here \(R\) is a \(3 \times 3\) rotation matrix (orthonormal, determinant +1). Note the subtle point: \(\mathbf{t}\) is <i>not</i> the camera position — it is the position of the vehicle origin expressed in camera coordinates. Mixing the two is a classic bug. The rotation is usually built from the three angles, for example \(R^{\top} = R_z(\text{yaw})\,R_y(\text{pitch})\,R_x(\text{roll})\,R_0\), where \(R_0\) is the fixed re-labelling of axes from vehicle to camera convention (camera \(z\) = vehicle \(x\), camera \(x\) = −vehicle \(y\), camera \(y\) = −vehicle \(z\)). The order matters: rotating 30° in yaw and then 60° in pitch is not the same as the reverse.</p>
<div class="box detail"><span class="box-title">INTERESTING DETAIL — ANGLES ARE FOR HUMANS, MATRICES ARE FOR COMPUTERS</span><p>Euler angles are intuitive and are what appears in specifications and diagnostic readouts, but they have a singularity ("gimbal lock") when the middle angle reaches ±90°. A mirror camera pitched 62° down is fine; a camera looking straight down would not be. Inside algorithms, use rotation matrices, rotation vectors (axis × angle, as in OpenCV's Rodrigues form) or quaternions, and convert to angles only for display.</p></div>
'''

S['s-2-3'] = r'''
<p>The ideal camera is a pinhole: every ray passes through one point, the projection centre. Placing an imaginary image plane at distance \(f\) in front of that centre, a point at camera coordinates \((X, Y, Z)\) lands where the straight line to the centre crosses the plane (Figure 4). Similar triangles give</p>
<div class="eq">\[ x = f\,\frac{X}{Z}, \qquad y = f\,\frac{Y}{Z} \]</div>
{{f-4}}
<p>To get pixels, we scale by the pixel size and shift to the top-left origin. All of this is collected in the <b>camera matrix</b> \(K\):</p>
<div class="eq">\[ K = \begin{pmatrix} f_x & s & c_x \\ 0 & f_y & c_y \\ 0 & 0 & 1 \end{pmatrix}, \qquad f_x = \frac{F}{p_x} \]</div>
<p>\(F\) is the physical focal length (mm) and \(p_x\) the pixel pitch, so \(f_x\) is the focal length <i>in pixels</i>: a 1.0 mm lens on a sensor with 3.0 µm pixels gives \(f \approx 333\) px. \((c_x, c_y)\) is the <b>principal point</b>, where the optical axis hits the sensor. It is close to, but never exactly at, the image centre, because the lens cannot be glued perfectly centred over the chip. The skew \(s\) is zero for all practical sensors, and \(f_x = f_y\) for square pixels.</p>
<div class="box practice"><span class="box-title">IN PRACTICE — FOR THE ISP TEAM</span><p>\(K\) belongs to a specific pixel grid. If the ISP crops a window starting at \((x_0, y_0)\) and then scales by \(s\), the intrinsics change to \(c_x' = (c_x - x_0)\,s\), \(c_y' = (c_y - y_0)\,s\), \(f' = f\,s\) (distortion coefficients defined on angles or on normalised coordinates stay the same). Binning, a changed sensor readout mode, a vertical flip or a different output resolution all require the same adaptation. Many "calibration is suddenly off by a constant" issues come from an ISP configuration change that nobody propagated into the geometry pipeline.</p></div>
'''

S['s-2-4'] = r'''
<p>The division by \(Z\) makes projection non-linear, which is awkward for algebra. The trick of projective geometry is to add one extra coordinate and agree that vectors which differ only by a scale factor describe the same point: \((u, v, 1) \sim (2u, 2v, 2) \sim (\lambda u, \lambda v, \lambda)\). Then the whole pinhole camera becomes a single matrix multiplication:</p>
<div class="eq">\[ \lambda \begin{pmatrix} u \\ v \\ 1 \end{pmatrix} = K\,[\,R \mid \mathbf{t}\,] \begin{pmatrix} X \\ Y \\ Z \\ 1 \end{pmatrix} = P \begin{pmatrix} X \\ Y \\ Z \\ 1 \end{pmatrix} \]</div>
<p>The \(3 \times 4\) <b>projection matrix</b> \(P\) contains all intrinsics and extrinsics of a pinhole camera. Homogeneous coordinates bring two more gifts. First, points at infinity become ordinary vectors with a last coordinate of zero — \((d_x, d_y, d_z, 0)\) is "infinitely far away in direction \(\mathbf{d}\)", which is exactly what a vanishing point is. Second, lines in the image are also 3-vectors \(\mathbf{l}\), and a point lies on a line when \(\mathbf{l}^{\top}\mathbf{x} = 0\); the line through two points is their cross product. Many geometric computations reduce to one-line vector operations.</p>
'''

S['s-2-5'] = r'''
<p>Most of what a surround-view system cares about lies on one plane: the road. For points on the ground, \(Z_v = 0\), so the third column of the rotation drops out and the projection becomes a \(3 \times 3\) matrix:</p>
<div class="eq">\[ \lambda \begin{pmatrix} u \\ v \\ 1 \end{pmatrix} = K\,[\,\mathbf{r}_1 \;\; \mathbf{r}_2 \;\; \mathbf{t}\,] \begin{pmatrix} X \\ Y \\ 1 \end{pmatrix} = H \begin{pmatrix} X \\ Y \\ 1 \end{pmatrix} \]</div>
<p>\(H\) is a <b>homography</b>: an invertible mapping between two planes that keeps straight lines straight but does not keep parallel lines parallel or lengths equal (Figure 5). It has 8 degrees of freedom (9 entries minus overall scale), so four point correspondences — for example the four corners of a known target on the floor — determine it completely. Its inverse \(H^{-1}\) takes the camera image back to the ground plane. That operation is called <b>inverse perspective mapping (IPM)</b>, and it is the mathematical core of every top view.</p>
{{f-5}}
<div class="box why"><span class="box-title">WHY IT MATTERS</span><p>Homographies explain four things you will meet constantly: why a top view is a cheap "image warp" rather than a 3D reconstruction; why four or more floor targets are enough to calibrate a camera's pose; why parallel parking lines in a top view are a sensitive indicator of calibration quality; and why anything that sticks out of the ground plane is drawn wrongly in a top view.</p></div>
'''

S['s-2-6'] = r'''
<p>All lines with the same 3D direction \(\mathbf{d}\) meet in the image at one <b>vanishing point</b>, the image of the point at infinity in that direction:</p>
<div class="eq">\[ \mathbf{v} \sim K\,R\,\mathbf{d} \]</div>
<p>It depends only on the rotation, not on where the camera is. All directions parallel to the ground plane produce vanishing points that lie on one line, the <b>horizon</b> \(\mathbf{l}_{\infty} \sim K^{-\top} R\,\mathbf{n}\), with \(\mathbf{n}\) the ground normal. Its height in the image encodes the camera pitch and its slope encodes the roll (Figure 6). For a pinhole camera with zero roll, the horizon row \(v_h\) gives the downward pitch directly: \(\text{pitch} = \arctan\big((c_y - v_h)/f\big)\) — ten pixels of horizon error at \(f = 1000\) px means 0.57° of pitch.</p>
{{f-6}}
'''

S['s-2-7'] = r'''
<p>One image cannot tell how far away something is. There are four ways around this, and every automotive system uses at least one:</p>
<ol>
<li><b>Assume a surface.</b> If the point lies on the flat ground, the ray from the camera intersects the plane \(z = 0\) at exactly one place. For a pinhole camera at height \(h\) pitched down by \(\beta\), a pixel in row \(v\) looks down at angle \(\alpha = \beta + \arctan\big((v - c_y)/f\big)\) and the ground distance is
<div class="eq">\[ d = \frac{h}{\tan\alpha}. \]</div>
This is how top views, guidelines and the distance of a detected object's ground-contact point are computed.</li>
<li><b>Use motion.</b> As the car moves, the same point is seen from different positions; triangulating gives depth (structure from motion). This needs accurate ego-motion, typically from wheel odometry.</li>
<li><b>Use a second camera.</b> Stereo, or two surround cameras in their overlap region.</li>
<li><b>Learn it.</b> Neural networks predict depth from appearance and context; they still need correct intrinsics to turn depth into 3D points.</li>
</ol>
<p>Because the ground distance depends on a ratio of small angles, it is very sensitive to calibration error for far points. Differentiating the formula above gives the rule of thumb</p>
<div class="eq">\[ \Delta d \approx \frac{d^2 + h^2}{h}\,\Delta\beta \qquad (\Delta\beta \text{ in radians}), \]</div>
<p>so the error grows with the <i>square</i> of the distance. Chapter 6 puts numbers on this.</p>
{{box:FOR THE CURIOUS}}
'''

S['s-3-2'] = r'''
<p>For normal and moderately wide lenses the standard description, used by OpenCV, MATLAB and most calibration tools, is the Brown–Conrady model. It starts from the ideal pinhole coordinates \(x_n = X/Z\), \(y_n = Y/Z\) and their radius \(r^2 = x_n^2 + y_n^2\), and moves each point by a polynomial:</p>
<div class="eq">\[ \begin{aligned} x_d &amp;= x_n\,(1 + k_1 r^2 + k_2 r^4 + k_3 r^6) + 2p_1 x_n y_n + p_2\,(r^2 + 2x_n^2) \\
y_d &amp;= y_n\,(1 + k_1 r^2 + k_2 r^4 + k_3 r^6) + p_1\,(r^2 + 2y_n^2) + 2p_2 x_n y_n \end{aligned} \]</div>
<p>followed by \(u = f_x x_d + c_x\), \(v = f_y y_d + c_y\). The \(k_i\) describe the radial part: negative \(k_1\) gives barrel, positive gives pincushion. The \(p_i\) describe <b>tangential (decentring) distortion</b>, which appears when lens elements are slightly shifted or tilted against each other or the sensor is not perfectly perpendicular to the optical axis. In well-made automotive cameras the tangential terms are small; many fisheye models do not include them at all and absorb the effect elsewhere.</p>
<div class="box detail"><span class="box-title">INTERESTING DETAIL — FORWARD IS EASY, BACKWARD IS NOT</span><p>The model maps an ideal point to a distorted pixel. The opposite direction — "which ray does this pixel see?" — has no closed-form solution for a polynomial and is computed iteratively (a few Newton steps) or tabulated. Good view-synthesis pipelines are therefore written <i>backwards</i>: for every output pixel they compute the ray it should show and then apply the easy forward model to find the source pixel in the camera image. Chapter 7 builds on this.</p></div>
'''

S['s-3-3'] = r'''
<p>Lens datasheets usually give distortion as a percentage at a field angle — for instance "−35 % at 60°" — meaning the real image height is 35 % smaller than an ideal pinhole would produce at that angle:</p>
<div class="eq">\[ D(\theta) = \frac{r_{\text{real}}(\theta) - r_{\text{ideal}}(\theta)}{r_{\text{ideal}}(\theta)} \cdot 100\,\%. \]</div>
<p>For fisheye lenses this number is not very useful, because the ideal pinhole image height \(f \tan\theta\) goes to infinity at 90°. Fisheye datasheets therefore provide a table of <b>real image height versus field angle</b> (often called the "f-θ" or "image height" table, straight from the optical design software) and sometimes a distortion relative to the ideal equidistant projection \(r = f\theta\) ("F-theta distortion"). That table is the nominal lens model; each produced unit deviates slightly from it, which is what per-unit intrinsic calibration measures.</p>
<div class="box practice"><span class="box-title">IN PRACTICE — WHAT VARIES FROM UNIT TO UNIT</span><p>The distortion curve is mostly fixed by the optical design and varies little between units. What varies more is the <b>principal point</b>, because the lens barrel is aligned to the sensor with a tolerance of some tens of micrometres — easily 5–20 pixels at 3 µm pixel pitch — and, to a lesser extent, the <b>focal length</b> (focus position, element spacing). Active alignment during camera assembly reduces these errors but does not remove them. This is why per-unit intrinsic calibration is standard for surround-view cameras and why the principal point is the parameter most worth checking first when a camera looks "slightly off".</p></div>
'''

S['s-3-4'] = r'''
<p>Brown–Conrady is a correction <i>on top of</i> the pinhole projection, which maps a ray at angle \(\theta\) from the axis to radius \(r = \tan\theta\). As \(\theta\) approaches 90°, \(\tan\theta\) grows without bound; at 90° and beyond it is undefined. A fisheye lens, however, images rays at 90° and even beyond at a finite radius. Trying to describe that with "pinhole plus a polynomial in \(r\)" requires huge, unstable coefficients and still fails near the edge. OpenCV's rational model (extra \(k_4\)–\(k_6\) in a denominator) stretches the usable range somewhat, but for fields of view much beyond ~120–140° a model built on the angle \(\theta\) itself is the right tool. That is the subject of Chapter 4.</p>
'''

# partial patches: (text the span starts with, text it ends with, replacement)
P = []
P.append(('<p data-p="16">The reason lies', '(Figure 9).</p>', r'''<p>The reason lies in the projection function. A pinhole maps a ray arriving at angle \(\theta\) from the optical axis to radius \(r = f\tan\theta\) on the sensor. Because \(\tan 90^\circ = \infty\), a ray at 90° would land infinitely far away; long before that, the edges of the image consume enormous sensor area. A fisheye lens is designed to bend the rays so that the radius grows roughly in proportion to the angle, \(r \approx f\theta\) — a ray at 90° then lands at a finite radius, and so does a ray at 95° (Figure 9).</p>'''))
P.append(('<p data-p="17">No real lens follows', 'to the actual lens.</p>', r'''<p>No real lens follows any of these exactly. Real automotive fisheyes are usually somewhere between equidistant and stereographic, optimised for sharpness and pixel distribution. That is why calibration does not just pick one formula but fits a flexible function \(r(\theta)\) to the actual lens.</p>'''))
P.append(('<p data-p="18">The right panel of Figure 10', 'and beyond.</p>', r'''<p>The right panel of Figure 10 is the key to understanding fisheye resolution. A fisheye spreads its pixels almost evenly over angles, so it is equally (and modestly) sharp everywhere. Our example camera, with \(f = 345\) px, gives about 6 pixels per degree. A child-sized object 0.3 m wide at 10 m distance covers 1.7° — about 10 pixels. That is enough to see it on a display but marginal for a reliable detector, which is why the useful range of surround-view perception is typically measured in metres rather than tens of metres, and why newer surround cameras move from ~1–2 MP to 3 MP and beyond.</p>'''))
P.append(('<div data-p="19" class="box practice"><span class="box-title">IN PRACTICE — ISP CONSIDERATIONS', '</div>', r'''<div class="box practice"><span class="box-title">IN PRACTICE — ISP CONSIDERATIONS FOR FISHEYE</span><ul>
<li>Auto-exposure statistics should ignore the black corners and the vehicle body, and weight the ground near the car more than the sky; otherwise a bright sky darkens exactly the region the driver needs.</li>
<li>Lens shading correction must be centred on the optical centre (≈ principal point), not on the sensor centre, and must not boost the black area outside the image circle.</li>
<li>Any crop, scaling or flip in the ISP changes the intrinsics (Section 2.3).</li></ul></div>'''))
for name, tex in (('Perspective (pinhole)', r'r = f\tan\theta'), ('Stereographic', r'r = 2f\tan(\theta/2)'), ('Equidistant', r'r = f\theta'),
                  ('Equisolid', r'r = 2f\sin(\theta/2)'), ('Orthographic', r'r = f\sin\theta')):
    P.append((f'<tr><td>{name}</td><td>', '</td>', f'<tr><td>{name}</td><td>\\({tex}\\)</td>'))

S['s-4-5'] = r'''
<p>A <i>camera model</i> is the formula — with parameters — that maps a 3D ray in camera coordinates to a pixel ("projection") and back ("unprojection"). Several families are in use. All of them share the same idea: describe the image radius as a function of the ray's angle from the optical axis (or something equivalent), then add the principal point.</p>
<h4>Kannala–Brandt (KB), "OpenCV fisheye"</h4>
<p>The most widespread model. With \(\theta = \operatorname{atan2}\big(\sqrt{X^2 + Y^2},\, Z\big)\) the angle of the ray from the optical axis, the distorted angle is a polynomial in \(\theta\):</p>
<div class="eq">\[ \theta_d = \theta\,(1 + k_1\theta^2 + k_2\theta^4 + k_3\theta^6 + k_4\theta^8), \qquad u = f_x\,\theta_d\,\frac{X}{\sqrt{X^2 + Y^2}} + c_x, \quad v = f_y\,\theta_d\,\frac{Y}{\sqrt{X^2 + Y^2}} + c_y \]</div>
<p>With all \(k_i = 0\) it is exactly the equidistant projection. Eight parameters \((f_x, f_y, c_x, c_y, k_1..k_4)\) describe nearly any automotive fisheye very accurately. This guide's simulations use it.</p>
<div class="box pitfall"><span class="box-title">PITFALL — THE 90° TRAP</span><p>OpenCV's <code>cv::fisheye</code> functions compute the angle from \(X/Z\) and \(Y/Z\), so they silently fail for rays at or beyond 90° from the optical axis — precisely the part of the image that a 190° lens adds. Production code should implement the model with \(\operatorname{atan2}\), as written above. Also check whether a supplier's "KB" uses \(\theta\) in radians (standard) and whether they include the linear term in the polynomial or in \(f\).</p></div>
<h4>Scaramuzza / OCamCalib polynomial</h4>
<p>This model works in the opposite direction: it describes the <i>ray</i> for a pixel. For a pixel at radius \(\rho\) from the centre, the ray is \((x,\ y,\ a_0 + a_2\rho^2 + a_3\rho^3 + a_4\rho^4)\), followed by an affine \(2 \times 2\) matrix that absorbs small sensor misalignments. Unprojection (pixel → ray) is closed-form and fast; projection needs a separately fitted inverse polynomial. It is used by the OCamCalib toolbox and MATLAB's fisheye calibrator, and appears in many supplier deliverables.</p>
<h4>Unified camera model (UCM) and its descendants</h4>
<p>A geometric idea: first project the point onto a unit sphere around the camera, then project that sphere point with an ordinary pinhole whose centre is shifted backwards by a distance \(\xi\) (Figure 11):</p>
<div class="eq">\[ x = \frac{X}{\xi\,\lVert\mathbf{X}\rVert + Z}, \qquad y = \frac{Y}{\xi\,\lVert\mathbf{X}\rVert + Z} \]</div>
<p>\(\xi = 0\) is the pinhole; larger \(\xi\) "pulls in" the wide angles and allows fields of view above 180°. Variants add parameters for accuracy while keeping a closed-form inverse: the <b>Extended UCM</b> (\(\alpha, \beta\)) and the <b>Double Sphere</b> model (\(\xi, \alpha\); two sphere projections in a row). They are popular in visual SLAM and odometry because both directions are cheap to compute and differentiate.</p>
{{f-11}}
<h4>Choosing a model</h4>
<table>
<tr><th>Model</th><th>Params (+ \(c_x, c_y\))</th><th>Pixel → ray</th><th>FOV &gt; 180°</th><th>Typical use</th></tr>
<tr><td>Kannala–Brandt</td><td>f (×2), k₁–k₄</td><td>iterative (Newton)</td><td>yes (with atan2)</td><td>OpenCV ecosystem, many SVS stacks</td></tr>
<tr><td>Scaramuzza polynomial</td><td>a₀, a₂–a₄, affine (3)</td><td>closed form</td><td>yes</td><td>OCamCalib, MATLAB, supplier data</td></tr>
<tr><td>UCM / EUCM</td><td>f, ξ (or α, β)</td><td>closed form</td><td>yes</td><td>SLAM, fast geometry</td></tr>
<tr><td>Double Sphere</td><td>f, ξ, α</td><td>closed form</td><td>yes</td><td>SLAM, visual-inertial odometry</td></tr>
<tr><td>Polynomial \(r(\theta)\)</td><td>a₁–a₄ (or more)</td><td>iterative</td><td>yes</td><td>datasets (e.g. WoodScape), lens-table fits</td></tr>
<tr><td>Generic / spline</td><td>many</td><td>lookup</td><td>yes</td><td>highest-accuracy metrology</td></tr>
</table>
<p>In practice the model is often dictated by the camera supplier's EEPROM format or the OEM's interface specification. Converting between models is possible by sampling one and fitting the other over the whole field of view — always check the fit residual at the edge of the image circle, not just the average.</p>
'''

S['s-4-6'] = r'''
<p>The most useful mental model for working with fisheye cameras is this: a calibrated camera is a pair of functions,</p>
<div class="eq">\[ \pi:\ \text{ray } \mathbf{d} \in \mathbb{R}^3 \ \mapsto\ \text{pixel } (u, v), \qquad \pi^{-1}:\ (u, v) \ \mapsto\ \text{unit ray } \mathbf{d}, \]</div>
<p>plus a validity check (is this ray inside the field of view, is this pixel inside the image circle and outside the vehicle mask?). Once you have them, every algorithm — top view, bowl view, guidelines, triangulation, pose estimation — can be written in terms of rays and becomes independent of the specific lens model. Good software architecture reflects this with a single <code>CameraModel</code> interface behind which KB, Scaramuzza or Double Sphere implementations can be swapped.</p>
'''

S['s-4-7'] = r'''
<ul>
<li><b>Radial lines stay straight.</b> Any line passing through the principal point remains straight in every radially symmetric model. A quick visual check of calibration: lines through the image centre should look straight in the raw image.</li>
<li><b>Straight lines become arcs</b>, approximately circles for equidistant-like lenses. The horizon becomes a curve unless it passes through the image centre — in mirror cameras looking steeply down it is a strong arc near the top of the image.</li>
<li><b>Objects at the edge look smaller and further away</b> than they are, because the periphery is compressed. Drivers need to be told that the raw fisheye image underestimates proximity at the sides.</li>
<li><b>Rotation changes appearance.</b> The same pedestrian looks different in the image centre and at the edge (squeezed, tilted). Neural networks for fisheye images must be trained on fisheye data covering all image regions (Chapter 8).</li>
<li><b>Distance on the sensor ≈ angle.</b> For an equidistant-like lens, the pixel distance from the principal point divided by \(f\) is roughly the angle in radians. With \(f = 345\) px, 600 px from the centre is about 100°.</li>
</ul>
'''

S['s-5-1'] = r'''
<p>For intrinsic calibration with a planar target, the unknowns are the intrinsic parameters \(\mathbf{k}\) (focal length, principal point, distortion coefficients) <i>and</i> the pose \((R_i, \mathbf{t}_i)\) of the target in every image \(i\) — the target poses are nuisance parameters, but they must be estimated too. The data are the detected image positions \(\mathbf{u}_{ij}\) of the target's known points \(\mathbf{X}_j\) (for example checkerboard corners). Calibration minimises the <b>reprojection error</b>, the distance between where the model predicts each point and where it was actually detected:</p>
<div class="eq">\[ E(\mathbf{k}, R_1, \mathbf{t}_1, \dots) = \sum_i \sum_j \big\| \mathbf{u}_{ij} - \pi(\mathbf{k};\ R_i\mathbf{X}_j + \mathbf{t}_i) \big\|^2 \]</div>
<p>This is a non-linear least-squares problem, solved with the Levenberg–Marquardt or a trust-region method. Because it adjusts the camera and all target poses jointly, it is a small instance of <b>bundle adjustment</b>, the same machinery used in photogrammetry and SLAM. The result is usually summarised as the RMS reprojection error in pixels.</p>
{{f-12}}
'''

S['s-5-4'] = r'''
{{orig-p:0}}
{{f-13}}
{{f-14}}
<table class="rows">
<tr><th>Parameter</th><th>True</th><th>(a) whole field</th><th>(b) centre only</th></tr>
<tr><th scope="row">Focal length \(f\) [px]</th><td>345.00</td><td>345.00</td><td>344.92</td></tr>
<tr><th scope="row">Principal point \(c_x, c_y\) [px]</th><td>640.70, 479.30</td><td>640.71, 479.22</td><td>640.70, 479.38</td></tr>
<tr><th scope="row">\(k_1,\ k_2,\ k_3\)</th><td>0.0400, −0.0060, 0.0010</td><td>0.0395, −0.0056, 0.0008</td><td>0.0414, −0.0096, 0.0046</td></tr>
<tr><th scope="row">Training RMS [px]</th><td>—</td><td>0.21</td><td>0.21</td></tr>
<tr><th scope="row">Max. model error, θ &lt; 60° [px]</th><td>—</td><td>0.18</td><td>0.10</td></tr>
<tr><th scope="row">Max. model error, whole field [px]</th><td>—</td><td>0.20</td><td>1.84</td></tr>
</table>
<div class="box why"><span class="box-title">WHY IT MATTERS</span><p>The RMS reprojection error only measures how well the model fits the points you gave it. It says nothing about regions without points. A calibration acceptance criterion should therefore include <b>coverage</b> (for example, minimum corner density in each ring of field angle) and <b>validation on independent data</b>, not just "RMS below X pixels". Note also how the distortion coefficients of run (b) look plausible and the focal length is nearly right: the problem is invisible in the parameter list.</p></div>
'''
P.append(('<ul data-p="24"><li><b>Focal length ↔ first', 'hard to diagnose.</p>', r'''<ul>
<li><b>Focal length ↔ first distortion coefficient.</b> Both scale the image radius; only data at large angles separates them.</li>
<li><b>Focal length ↔ target distance.</b> Separated only by tilted views.</li>
<li><b>Principal point ↔ camera rotation.</b> Shifting \(c_x\) by a few pixels looks almost like a small yaw of the camera. When intrinsics are fixed at the camera supplier and extrinsics are calibrated later on the vehicle, a principal-point error is partly absorbed into the extrinsic angles. The pair then works well near the EOL targets but not everywhere — a "compensating error" that is hard to diagnose.</li>
</ul>'''))
P.append(('<figure data-p="27" id="f-p27-17"', '<p data-p="27">1.3 m</p>', r'''<table class="rows">
<tr><th>Ground distance</th><th>pitch error 0.25°</th><th>0.5°</th><th>1.0°</th></tr>
<tr><th scope="row">3 m</th><td>4 cm</td><td>9 cm</td><td>18 cm</td></tr>
<tr><th scope="row">5 m</th><td>12 cm</td><td>24 cm</td><td>50 cm</td></tr>
<tr><th scope="row">8 m</th><td>29 cm</td><td>61 cm</td><td>1.3 m</td></tr>
</table>'''))
P.append(('re:<figure data-p="28" id="f-p28-18".*?id="f-p28-21".*?</figure>', None, r'''<table class="rows">
<tr><th>Camera</th><th>Corners</th><th>True yaw / pitch / roll [°]</th><th>Estimated [°]</th><th>Position error [mm]</th></tr>
<tr><th scope="row">Front</th><td>50</td><td>0.60 / 18.90 / −0.40</td><td>0.71 / 18.96 / −0.36</td><td>1, −5, 1</td></tr>
<tr><th scope="row">Rear</th><td>50</td><td>179.20 / 31.20 / 0.50</td><td>179.30 / 31.19 / 0.53</td><td>−1, 5, −1</td></tr>
<tr><th scope="row">Left</th><td>100</td><td>91.10 / 60.80 / 0.90</td><td>91.08 / 60.82 / 0.89</td><td>−1, 1, 0</td></tr>
<tr><th scope="row">Right</th><td>100</td><td>−90.70 / 62.90 / −1.20</td><td>−90.69 / 62.97 / −1.18</td><td>0, −2, 1</td></tr>
</table>'''))
P.append(('Start the routine</b> through the diagnostic interface (typically a UDS RoutineControl', 'RoutineControl', 'Start the routine</b> through the diagnostic interface (typically a UDS <i>RoutineControl</i>'))
P.append(('the Perspective-n-Point (PnP)', '(PnP)', 'the <i>Perspective-n-Point</i> (PnP)'))
P.append(('(readable with ReadDataByIdentifier)', 'Identifier)', '(readable with <i>ReadDataByIdentifier</i>)'))
P.append(('<b>Store and report:</b>', 'report:</b>', '<b>Store and report</b>:'))
P.append(('<b>how well the</b> car', '<b>known.</b>', "<b>how well the car's pose in the station is known</b>."))

S['s-7-1'] = r'''
<p>A synthetic view is defined by three things: a <b>virtual camera</b> (where the viewer's eye is and what lens it has), a <b>model of the world's surface</b> (what we assume the scene looks like in 3D), and the <b>real cameras</b> with their calibration. For every pixel of the output image:</p>
<ol>
<li>compute the ray the virtual camera sees through that pixel;</li>
<li>intersect it with the assumed surface — this gives a 3D point \(\mathbf{S}\);</li>
<li>project \(\mathbf{S}\) into each real camera \(k\) that can see it: \(\mathbf{u}_k = \pi_k\big(R_k(\mathbf{S} - \mathbf{C}_k)\big)\);</li>
<li>sample the camera images at \(\mathbf{u}_k\) and blend.</li>
</ol>
<p>Steps 1–3 depend only on geometry, not on image content. As long as the calibration and the virtual camera do not change, they are computed once and stored as a <b>lookup table (LUT)</b>: for each output pixel, which camera(s), which source pixel(s), which blend weight. At runtime only step 4 is executed — a pure memory-access operation that hardware does very efficiently (Chapter 9). Working backwards from the output pixel guarantees that every output pixel gets a value: no holes, no double writes.</p>
<table>
<tr><th>View</th><th>Assumed surface</th><th>Consequence</th></tr>
<tr><td>Single-camera dewarp</td><td>none needed (sphere at infinity)</td><td>Virtual and real camera share the projection centre, so the result is geometrically exact for every object at every distance. Only resolution and field of view are traded.</td></tr>
<tr><td>Top view</td><td>flat ground, \(z = 0\)</td><td>Exact for road markings; everything above the ground is smeared outward.</td></tr>
<tr><td>3D bowl view</td><td>flat floor near the car, rising walls further out</td><td>Near ground correct, distant objects look upright; objects between floor and wall are distorted.</td></tr>
</table>
'''
P.append(('<li><b>Rectilinear</b> ("normal") <b>view</b>', '<b>view</b>', '<li><b>Rectilinear ("normal") view</b>'))
P.append(('road-wheel angle <i>δ</i> and the wheelbase <i>L</i> , the single-track (bicycle) model gives a turning radius <i>R</i> = <i>L</i>/ tan <i>δ</i> about', None,
          r'road-wheel angle \(\delta\) and the wheelbase \(L\), the single-track (bicycle) model gives a turning radius \(R = L/\tan\delta\) about'))
P.append(('ground position (<i>X</i>, <i>Y</i> , 0) in', ' in', r'ground position \((X, Y, 0)\) in'))

S['s-8-2'] = r'''
<p>A detector outputs pixels. To know where a pedestrian or a kerb is, the system typically takes the point where the object touches the ground (the bottom-centre of a box, or the lower edge of a segmentation mask), converts it into a ray with \(\pi^{-1}\), rotates it into vehicle coordinates with the extrinsics, and intersects it with the ground plane:</p>
<div class="eq">\[ \mathbf{S} = \mathbf{C} + s\,\mathbf{d}_v, \qquad s = -\frac{C_z}{d_{v,z}}, \qquad \mathbf{d}_v = R^{\top}\pi^{-1}(u, v). \]</div>
<p>This is the same flat-ground mathematics as the top view, with the same sensitivities: the distance error grows with the square of the distance for a pitch error (Section 6.1), and a sloped driveway or a kerb violates the \(z = 0\) assumption directly. A few pixels of error in the detected contact point matter as much as calibration: at 6 pixels per degree, one pixel is 0.17° — comparable to a good extrinsic calibration.</p>
'''
P.append(('to reach <i>d h</i>/(<i>h</i> − <i>H</i>) ;', ';', r'to reach \(d\,h/(h - H)\);'))
P.append(('An object of height <i>H</i> at distance <i>d</i> from a camera at height <i>h</i>', '<i>h</i>', r'An object of height \(H\) at distance \(d\) from a camera at height \(h\)'))
P.append(('virtual camera of <b>Figure</b> 27.', '27.', 'virtual camera of Figure 27.'))

S['s-0-x3'] = r'''
<div class="cards tight">
<div class="card"><span class="n">~190°</span><p>horizontal field of view of a typical surround-view fisheye camera</p></div>
<div class="card"><span class="n">4</span><p>cameras cover 360° around the car: grille, tailgate, two mirrors</p></div>
<div class="card"><span class="n">0.5 m</span><p>ground-distance error at 5 m from a 1° pitch error (camera 1 m high)</p></div>
<div class="card"><span class="n">&lt;0.3 px</span><p>typical target-based intrinsic reprojection error (RMS)</p></div>
<div class="card"><span class="n">~4 cm</span><p>sideways shift at 5 m from a 0.5° yaw error</p></div>
<div class="card"><span class="n">1 LUT</span><p>per view: all geometry is pre-computed into a pixel lookup table</p></div>
<div class="card"><span class="n">8 DoF</span><p>a homography: ground plane ↔ image, the core of the top view</p></div>
<div class="card"><span class="n">6 DoF</span><p>per camera extrinsics: 3 rotations + 3 translations</p></div>
</div>
<div class="box numbers"><span class="box-title">ABOUT THE SIMULATED FIGURES</span><p>The rig used throughout: front camera in the grille at 0.62 m height pitched 18° down, rear camera on the tailgate at 0.95 m pitched 32° down, mirror cameras at 1.0 m looking 62° down. All four use the same fisheye lens model (Kannala–Brandt, \(f = 345\) px, 1280 × 960 px, ~195° horizontal field of view). The vehicle frame follows ISO 8855: \(x\) forward, \(y\) left, \(z\) up, origin on the ground below the rear-axle centre. Numbers quoted from the simulations are labelled as such; numbers about industry practice are typical orders of magnitude and vary between OEMs, suppliers and camera generations.</p></div>
'''

S['s-11-2'] = r'''
<table class="formulas">
<tr><th>Concept</th><th>Formula</th></tr>
<tr><td>Rigid transform</td><td>\(\mathbf{X}_c = R(\mathbf{X}_v - \mathbf{C}) = R\mathbf{X}_v + \mathbf{t},\ \ \mathbf{t} = -R\mathbf{C}\)</td></tr>
<tr><td>Pinhole projection</td><td>\(u = f_x X/Z + c_x,\ \ v = f_y Y/Z + c_y;\ \ \lambda(u, v, 1)^{\top} = K[R \mid \mathbf{t}](X, Y, Z, 1)^{\top}\)</td></tr>
<tr><td>Focal length in pixels</td><td>\(f = F/p\) (focal length / pixel pitch), e.g. 1.0 mm / 3 µm ≈ 333 px</td></tr>
<tr><td>Ground homography</td><td>\(H = K[\mathbf{r}_1\ \mathbf{r}_2\ \mathbf{t}]\), 8 DoF, ≥ 4 point pairs; IPM uses \(H^{-1}\)</td></tr>
<tr><td>Vanishing point / horizon</td><td>\(\mathbf{v} \sim KR\mathbf{d};\ \ \mathbf{l}_{\infty} \sim K^{-\top}R\mathbf{n}\)</td></tr>
<tr><td>Flat-ground distance</td><td>\(d = h/\tan\alpha;\ \ \Delta d \approx \dfrac{d^2 + h^2}{h}\,\Delta\beta\)</td></tr>
<tr><td>Brown–Conrady radial</td><td>\(x_d = x_n(1 + k_1 r^2 + k_2 r^4 + k_3 r^6)\) + tangential \(p_1, p_2\)</td></tr>
<tr><td>Fisheye projections</td><td>equidistant \(r = f\theta\); equisolid \(2f\sin\frac{\theta}{2}\); stereographic \(2f\tan\frac{\theta}{2}\)</td></tr>
<tr><td>Kannala–Brandt</td><td>\(\theta_d = \theta(1 + k_1\theta^2 + k_2\theta^4 + k_3\theta^6 + k_4\theta^8),\ \ r = f\,\theta_d\)</td></tr>
<tr><td>Unified camera model</td><td>\(x = X/(\xi\lVert\mathbf{X}\rVert + Z)\)</td></tr>
<tr><td>Reprojection error</td><td>\(E = \sum_{ij} \lVert \mathbf{u}_{ij} - \pi(\mathbf{k}; R_i\mathbf{X}_j + \mathbf{t}_i) \rVert^2\)</td></tr>
<tr><td>Intrinsics after ISP crop + scale</td><td>\(c' = (c - x_0)\,s,\ \ f' = f\,s\)</td></tr>
<tr><td>Top-view smear of an object</td><td>height \(H\) at distance \(d\), camera height \(h\): painted out to \(d\,h/(h - H)\)</td></tr>
<tr><td>Dynamic guideline radius</td><td>\(R = L/\tan\delta\) (wheelbase \(L\), road-wheel angle \(\delta\))</td></tr>
</table>
'''
P.append(('<div data-p="45" class="box practice"><span class="box-title">IN PRACTICE — THE 10-MINUTE', '</div>', r'''<div class="box practice"><span class="box-title">IN PRACTICE — THE 10-MINUTE CALIBRATION SANITY CHECK</span><ol>
<li>Look at the raw image: lines through the principal point should be straight.</li>
<li>Dewarp to a rectilinear view: straight building edges and lane lines should be straight across the whole view.</li>
<li>Project a few known ground points (e.g. corners of a floor mat at measured positions) into the image and compare.</li>
<li>Look at the top view on a parking lot: lines parallel, continuous across seams, slot widths correct.</li>
<li>Load the vehicle or open/close mirrors and repeat step 4.</li></ol></div>'''))
P.append(('<li><b>Cross-checks between</b> cameras.', 'cameras.', '<li><b>Cross-checks between cameras.</b>'))
P.append(('(<i>c</i> ​, <i>c</i> ​) <i>x y</i>', '<i>x y</i>', r'\((c_x, c_y)\)'))
P.append(('<i>θ</i> in degrees vs radians', 'radians', r'\(\theta\) in degrees vs radians'))
