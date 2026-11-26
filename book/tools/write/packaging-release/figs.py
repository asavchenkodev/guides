"""Figures for ch/packaging-release.html (Packaging, CI/CD and release engineering)."""
from pathlib import Path
from svglib import Svg, C, Timeline

HERE = Path(__file__).resolve().parent
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


# ---------------------------------------------------------------- 1.1 overview
@fig('overview')
def _():
    s = Svg(600, 268, 'f11', 'One commit of framegrab travels through CI, a release step and three delivery paths: '
            'Linux packages for engineers, a container image deployed to a cluster, and a signed update bundle for camera boxes.')
    s.box(8, 108, 66, 50, 'commit', ['main, PR', 'or tag'], kind='idle', size=6.3)
    s.line(74, 133, 92, 133, C['teal'], 1.2, arrow='t')
    s.box(92, 70, 118, 126, 'CI pipeline', ['build matrix', 'tests', 'package: deb, rpm,', 'AppImage, Flatpak,', 'image, OTA bundle', 'Ch. 5–6'],
          kind='run', size=6.3)
    s.line(210, 133, 228, 133, C['teal'], 1.2, arrow='t')
    s.box(228, 88, 104, 90, 'Release', ['version from tag', 'notes, SBOM', 'signatures', 'promote, not rebuild', 'Ch. 7–8'], kind='work', size=6.3)
    ys = [(14, 'Engineers’ Linux machines', ['apt/dnf repository: deb, rpm (Ch. 2)', 'AppImage, Flatpak, Snap (Ch. 3–4)',
                                                   'user or package manager pulls']),
          (100, 'framegrab-ingest service', ['container image in a registry', 'rolling or canary rollout (Ch. 9)',
                                             'we push; rollback in minutes']),
          (186, 'Camera boxes in vehicles', ['signed A/B bundle, delta (Ch. 10)', 'Uptane metadata, phased fleet',
                                             'device pulls; must never brick'])]
    for y, t, rows in ys:
        s.box(372, y, 220, 66, t, rows, kind='ok' if y == 100 else 'idle', size=6.3, align='start')
        s.path(f'M332 133 C352 133 352 {y + 33} 372 {y + 33}', C['teal'], 1.1, arrow='t')
    s.text(300, 262, 'Build once, then the same signed bits move outward; each destination has its own failure mode.',
           size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.2 deb vs rpm anatomy
@fig('deb-rpm')
def _():
    s = Svg(600, 262, 'f21', 'Inside a .deb and an .rpm. The deb is an ar archive of three members; the rpm is a lead, '
            'a signature header, a header with all metadata and a compressed cpio payload.')
    s.text(150, 14, 'framegrab_1.4.0-1_amd64.deb (3 484 bytes)', size=7.2, weight=600)
    s.rect(14, 22, 272, 206, C['paper'], C['ink'], 1.0)
    s.text(22, 34, 'ar archive (!<arch>)', size=6.4, anchor='start', fill=C['muted'], mono=True)
    s.box(24, 42, 252, 26, 'debian-binary', ['"2.0" – format version'], kind='idle', size=6.2)
    s.box(24, 74, 252, 64, 'control.tar.xz', ['control: Package, Version, Architecture,', 'Depends: libc6 (>= 2.34), zlib1g (>= 1:1.2.0)',
                                               'postinst, prerm, … maintainer scripts', 'md5sums, conffiles'], kind='work', size=6.2)
    s.box(24, 144, 252, 52, 'data.tar.xz', ['./usr/bin/framegrab', './usr/share/applications/framegrab.desktop',
                                             './usr/share/doc/framegrab/copyright'], kind='run', size=6.2)
    s.text(150, 214, 'signature: none inside; trust comes from the', size=6.2, fill=C['red'])
    s.text(150, 222, 'signed repository index (Section 8.2)', size=6.2, fill=C['red'])
    s.text(450, 14, 'framegrab-1.4.0-1.x86_64.rpm (14 588 bytes)', size=7.2, weight=600)
    s.rect(314, 22, 272, 206, C['paper'], C['ink'], 1.0)
    s.box(324, 30, 252, 24, 'lead (96 bytes)', ['legacy magic ed ab ee db, kept for file(1)'], kind='idle', size=6.2)
    s.box(324, 60, 252, 34, 'signature header', ['SHA-256 digests of header and payload,', 'OpenPGP signature (rpmsign)'], kind='lock', size=6.2)
    s.box(324, 100, 252, 74, 'header', ['Name, Version, Release, Arch, License', 'Requires: libc.so.6(GLIBC_2.34)(64bit),',
                                         '  libz.so.1(ZLIB_1.2.0)(64bit), /bin/sh', 'Provides, scriptlets (%post), file list',
                                         'with digests, modes, owners'], kind='work', size=6.2, align='start')
    s.box(324, 180, 252, 40, 'payload: compressed cpio', ['/usr/bin/framegrab', '/usr/share/applications/framegrab.desktop'], kind='run', size=6.2)
    s.text(300, 248, 'Both carry the same three things: files, metadata with a dependency contract, and scripts that run as root.',
           size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.5 dpkg upgrade order
@fig('upgrade')
def _():
    s = Svg(600, 196, 'f22', 'Order in which dpkg runs maintainer scripts when framegrab 1.4.0 replaces 1.3.2: old prerm, '
            'new preinst, unpack, old postrm, then the new postinst configure step.')
    lanes = [(28, 'old package 1.3.2'), (78, 'dpkg itself'), (128, 'new package 1.4.0')]
    for y, l in lanes:
        s.text(8, y + 18, l, size=6.6, anchor='start', weight=600)
        s.line(100, y + 42, 592, y + 42, C['line'], 0.6, dash='2 3')
    steps = [(0, 0, '1  prerm', 'upgrade 1.4.0', 'stop the service'),
             (1, 2, '2  preinst', 'upgrade 1.3.2', 'migrate before unpack'),
             (2, 1, '3  unpack', 'new files replace', 'old ones (rename)'),
             (3, 0, '4  postrm', 'upgrade 1.4.0', 'old script, new files'),
             (4, 1, '5  remove', 'files only in 1.3.2', 'conffiles kept'),
             (5, 2, '6  postinst', 'configure 1.3.2', 'start, reload units')]
    for i, lane, t, a, b in steps:
        x = 104 + i * 82
        y = lanes[lane][0]
        s.box(x, y, 76, 40, t, [a, b], kind='lock' if lane != 1 else 'idle', size=5.9, tsize=6.6)
        if i:
            px = 104 + (i - 1) * 82 + 76
            py = lanes[steps[i - 1][1]][0] + 20
            s.line(px, py, x, y + 20, C['teal'], 1.0, arrow='t')
    s.text(300, 186, 'A failure in step 1 or 2 aborts cleanly; after step 3 dpkg must unwind, and scripts must survive being run twice.',
           size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.5 three linking strategies
@fig('linking')
def _():
    s = Svg(600, 236, 'f31', 'Three ways to make framegrab run on many Linux distributions, what each package contains, '
            'what it still needs from the host, and its size from the experiment.')
    cols = [
        ('Dynamic, old baseline', 'run', ['framegrab (14 KB)'], ['glibc ≥ the build host’s', 'zlib (libz.so.1)', 'from the distribution'],
         ['small; security fixes', 'come with the distro', 'build on the oldest', 'target (manylinux idea)']),
        ('Fully static', 'work', ['framegrab, libc and zlib', 'in one file', 'musl: 71 KB', 'glibc: 1 MB'], ['only the kernel', '(system call ABI)'],
         ['runs anywhere', 'no NSS, dlopen, GL;', 'you ship every fix', 'LGPL relink duty']),
        ('Bundled, $ORIGIN', 'ok', ['framegrab', 'usr/lib/libz.so.1', 'RUNPATH=$ORIGIN/../lib'], ['glibc ≥ baseline', 'GPU driver, libGL', 'desktop services'],
         ['what AppImage does', 'never bundle glibc', 'or GPU drivers', 'you own CVEs of bundle'])]
    for i, (t, k, pkg, host, notes) in enumerate(cols):
        x = 10 + i * 196
        s.text(x + 90, 14, t, size=7.4, weight=600)
        s.box(x, 22, 180, 70, 'in the package', pkg, kind=k, size=6.3)
        s.line(x + 90, 92, x + 90, 106, C['muted'], 1.0, arrow='a')
        s.box(x, 106, 180, 58, 'needed from the host', host, kind='idle', size=6.3)
        s.lines(x + 90, 180, notes, size=6.3, fill=C['ink'])
    s.text(300, 228, 'glibc is forward-compatible only: a binary runs on the glibc it was linked against or newer, never older.',
           size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 AppImage / Flatpak / Snap
@fig('appfmt')
def _():
    s = Svg(600, 232, 'f41', 'Stacks of the three application formats. AppImage is one file mounted with FUSE and uses host '
            'libraries without a sandbox. Flatpak runs an app on a shared runtime inside a bubblewrap sandbox and talks to '
            'the host through portals. Snap mounts the app and a base snap with snapd and confines it with AppArmor and seccomp.')
    data = [
        ('AppImage', [('one file you download', ['ELF runtime (≈ 0.9 MB) +', 'squashfs: AppRun, usr/bin,', 'usr/lib (bundled libs)'], 'work'),
                      ('at start', ['FUSE mounts the image at', '/tmp/.mount_XXXX, runs AppRun'], 'run'),
                      ('sandbox', ['none: user’s full rights'], 'bad'),
                      ('from the host', ['glibc, GL/GPU driver,', 'fonts, desktop, FUSE'], 'idle'),
                      ('updates', ['optional: zsync from', '.upd_info URL; no store'], 'idle')]),
        ('Flatpak', [('app + runtime', ['app: OSTree commit', 'runtime: org.freedesktop.', 'Platform, GNOME, KDE (shared)'], 'work'),
                     ('at start', ['bubblewrap: namespaces,', 'seccomp, /app and /usr'], 'run'),
                     ('sandbox', ['finish-args permissions;', 'portals for files, camera'], 'ok'),
                     ('from the host', ['kernel, GPU driver via', 'GL extension, D-Bus'], 'idle'),
                     ('updates', ['OSTree deltas from a', 'remote (Flathub)'], 'idle')]),
        ('Snap', [('app snap + base snap', ['squashfs, mounted under', '/snap/<name>/<rev>', 'base: core22, core24'], 'work'),
                  ('at start', ['snapd sets up a mount', 'namespace, runs the app'], 'run'),
                  ('sandbox', ['strict: AppArmor, seccomp,', 'interfaces; or classic'], 'ok'),
                  ('from the host', ['kernel, snapd, AppArmor', 'for full confinement'], 'idle'),
                  ('updates', ['automatic refresh from', 'the Snap Store channels'], 'idle')])]
    for i, (t, rows) in enumerate(data):
        x = 8 + i * 198
        s.text(x + 92, 14, t, size=7.8, weight=600)
        y = 22
        for title, r, k in rows:
            h = 14 + 8.6 * len(r)
            s.box(x, y, 184, h, title, r, kind=k, size=6.2, tsize=6.6)
            y += h + 5
    return s.render()


# ---------------------------------------------------------------- 5.3 pipeline DAG
@fig('dag')
def _():
    s = Svg(600, 230, 'f51', 'The framegrab pipeline as a dependency graph. Lint runs first; four build-and-test legs run in '
            'parallel; packaging and integration tests wait for their inputs; the slowest chain is the critical path.')
    s.box(8, 90, 58, 34, 'lint', ['1 min'], kind='run', size=6.2)
    legs = [('x86-64 gcc', '9 + 4'), ('x86-64 clang', '8 + 4'), ('aarch64', '12 + 6 (QEMU)'), ('ASan + UBSan', '11 + 7')]
    for i, (n, t) in enumerate(legs):
        y = 14 + i * 48
        crit = i == 2
        s.box(96, y, 104, 36, 'build + test', [n, t + ' min'], kind='bad' if crit else 'work', size=6.1)
        s.line(66, 107, 96, y + 18, C['red'] if crit else C['muted'], 1.2 if crit else 0.8, arrow='r' if crit else 'a')
    pk = [('package x86', 'deb, rpm, AppImage', 1, 30), ('package arm', 'deb, image, bundle', 2, 84)]
    for t, r, src, y in pk:
        crit = src == 2
        s.box(240, y, 104, 36, t, [r, '2 min'], kind='bad' if crit else 'work', size=6.1)
        s.line(200, 14 + (src - 1) * 48 + 18, 240, y + 18, C['muted'], 0.8, arrow='a')
        if crit:
            s.line(200, 14 + 2 * 48 + 18, 240, y + 18, C['red'], 1.2, arrow='r')
    s.line(200, 14 + 0 * 48 + 18, 240, 30 + 18, C['muted'], 0.8, arrow='a')
    s.line(200, 14 + 3 * 48 + 18, 240, 154, C['muted'], 0.8, arrow='a')
    s.box(240, 140, 104, 30, 'sanitizer report', ['artifact only'], kind='idle', size=6.1)
    s.box(384, 56, 92, 40, 'integration', ['packages on 3', 'distros, 6 min'], kind='bad', size=6.1)
    s.line(344, 48, 384, 70, C['muted'], 0.8, arrow='a')
    s.line(344, 102, 384, 80, C['red'], 1.2, arrow='r')
    s.box(508, 60, 84, 32, 'publish', ['sign, upload 1 min'], kind='bad', size=6.1)
    s.line(476, 76, 508, 76, C['red'], 1.2, arrow='r')
    s.text(300, 210, 'Critical path (red): 1 + 12 + 6 + 2 + 6 + 1 = 28 min. Speeding up the x86 legs changes nothing;',
           size=6.5, fill=C['red'])
    s.text(300, 221, 'caching the aarch64 build or running its tests on native Arm runners does.', size=6.5, fill=C['red'])
    return s.render()


FIGS['pipe-plot'] = dyn(600, 230, 'f52', 'Gantt chart of the framegrab pipeline computed from the controls: jobs per runner over time, '
                        'with wall-clock time and runner minutes.', 'pp-dyn')


# ---------------------------------------------------------------- 5.4 semantic conflict + merge queue
@fig('mergeq')
def _():
    s = Svg(600, 206, 'f53', 'Why two green pull requests can break main, and how a merge queue prevents it.', svg_id='mq-svg')
    s.raw('<style>#mq-svg [data-step]:not(.on){opacity:0}</style>')
    y0 = 100
    s.text(8, y0 + 3, 'main', size=7, anchor='start', weight=600)
    s.line(36, y0, 590, y0, C['line'], 1.4)
    s.circle(60, y0, 6, C['green_bg'], C['green_d'], 1.2)
    s.text(60, y0 + 18, 'M', size=6.6)
    s.g(step='1 2 3 4')
    s.path(f'M60 {y0} C80 {y0} 80 40 110 40 L180 40', C['teal'], 1.1)
    s.box(180, 26, 150, 28, 'PR A: rename foo() to bar()', ['CI on M: green'], kind='ok', size=6.1)
    s.path(f'M60 {y0} C80 {y0} 80 160 110 160 L180 160', C['amber'], 1.1)
    s.box(180, 146, 150, 28, 'PR B: new call to foo()', ['CI on M: green'], kind='ok', size=6.1)
    s.end()
    s.g(step='2 3')
    s.path(f'M330 40 C360 40 360 {y0} 380 {y0}', C['teal'], 1.1, arrow='t')
    s.circle(380, y0, 6, C['green_bg'], C['green_d'], 1.2)
    s.text(380, y0 + 18, 'M+A green', size=6.4)
    s.end()
    s.g(step='3')
    s.path(f'M330 160 C440 160 440 {y0} 470 {y0}', C['amber'], 1.1, arrow='k')
    s.circle(470, y0, 6, C['red_bg'], C['red'], 1.4)
    s.text(470, y0 + 18, 'M+A+B red', size=6.4, fill=C['red'], weight=600)
    s.text(470, y0 - 12, 'undefined reference to foo()', size=6.2, fill=C['red'])
    s.end()
    s.g(step='4')
    s.rect(400, 136, 186, 50, C['amber_bg'], C['amber'], 0.9)
    s.text(493, 149, 'merge queue: test B on M+A first', size=6.4, weight=600)
    s.text(493, 161, 'build fails in the queue, B is ejected', size=6.2)
    s.text(493, 173, 'main never sees the broken combination', size=6.2, fill=C['green_d'])
    s.path(f'M330 160 L400 160', C['amber'], 1.1, arrow='k')
    s.end()
    return s.render()


# ---------------------------------------------------------------- 5.7 OIDC
@fig('oidc')
def _():
    s = Svg(600, 196, 'f54', 'Short-lived credentials for a CI job through OIDC: the CI platform issues a signed identity token, '
            'the cloud checks its claims against a trust policy and returns a credential valid for minutes.')
    s.box(10, 60, 120, 66, 'release job', ['framegrab, tag v1.4.0', 'permissions:', 'id-token: write'], kind='run', size=6.2)
    s.box(190, 10, 160, 54, 'CI OIDC issuer', ['signs a short-lived JWT:', 'repo, ref=refs/tags/v1.4.0,', 'workflow, environment'], kind='work', size=6.2)
    s.box(190, 118, 160, 66, 'cloud STS / registry', ['trust policy: issuer +', 'sub = repo:org/framegrab:', 'environment:release', '→ temporary credential'], kind='lock', size=6.2)
    s.box(420, 66, 170, 54, 'registry, signing service', ['push image, sign bundle', 'credential expires in ≈ 1 h', 'nothing stored in CI'], kind='ok', size=6.2)
    s.line(130, 76, 190, 40, C['teal'], 1.0, arrow='t'); s.text(150, 50, '1 request', size=6, fill=C['muted'])
    s.line(190, 50, 130, 84, C['teal'], 1.0, arrow='t'); s.text(160, 76, '2 JWT', size=6, fill=C['muted'])
    s.line(130, 110, 190, 146, C['teal'], 1.0, arrow='t'); s.text(150, 140, '3 exchange', size=6, fill=C['muted'])
    s.line(350, 146, 420, 104, C['teal'], 1.0, arrow='t'); s.text(395, 140, '4 use', size=6, fill=C['muted'])
    s.text(420, 18, 'instead of: a long-lived key in', size=6.3, anchor='start', fill=C['red'])
    s.text(420, 28, 'CI secrets, valid for months, usable', size=6.3, anchor='start', fill=C['red'])
    s.text(420, 38, 'by any job that can read it', size=6.3, anchor='start', fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 6.2 cache key lookup
@fig('cachekey')
def _():
    s = Svg(600, 214, 'f61', 'How a CI cache lookup works: an exact key match restores and skips saving; a prefix match through '
            'restore keys restores an older cache and saves a new one at the end; a miss starts empty.')
    s.box(8, 12, 584, 36, 'key = ccache-linux-gcc13-<hash(conan.lock)>-<commit>',
          ['restore-keys: ccache-linux-gcc13-<hash(conan.lock)>-   then   ccache-linux-gcc13-'], kind='work', size=6.4, tsize=7)
    cases = [('exact hit', 'ok', ['same key exists', 'restore, build is fast', 'skip save (keys immutable)']),
             ('prefix hit', 'run', ['newest cache whose key', 'starts with a restore key', 'restore, build, save new key']),
             ('miss', 'bad', ['nothing matches', 'empty cache, full build', 'save under the key'])]
    for i, (t, k, r) in enumerate(cases):
        x = 30 + i * 190
        s.box(x, 76, 160, 54, t, r, kind=k, size=6.3)
        s.line(300, 48, x + 80, 76, C['muted'], 0.9, arrow='a')
    s.text(300, 152, 'Scope: a branch reads its own caches and the default branch’s, never another PR’s.', size=6.5)
    s.text(300, 166, 'GitHub Actions: 10 GB per repository by default, least recently used evicted, unused for 7 days deleted.',
           size=6.5, fill=C['muted'])
    s.text(300, 186, 'The key names the inputs that change the output; anything left out becomes a stale-cache bug,',
           size=6.5, fill=C['red'])
    s.text(300, 197, 'anything needless in it (a timestamp) turns every run into a miss.', size=6.5, fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 7.5 release train
@fig('train')
def _():
    s = Svg(600, 172, 'f71', 'A release train with a four-week cadence: a release branch is cut from main on a fixed date, '
            'stabilised for four weeks while main moves on, released, and patched by cherry-picks from main.')
    tl = Timeline(s, ['main', 'release/1.4', 'release/1.5', 'release/1.6'], x0=76, y0=16, lane_h=22, gap=10, t0=0, t1=12)
    tl.seg(0, 0, 12, 'features land daily behind flags; always releasable', kind='run')
    tl.seg(1, 0, 4, 'stabilise: fixes only', kind='work'); tl.seg(1, 4, 8.6, 'supported', kind='ok')
    tl.seg(2, 4, 8, 'stabilise', kind='work'); tl.seg(2, 8, 12, 'supported', kind='ok')
    tl.seg(3, 8, 12, 'stabilise', kind='work')
    for lane, t in [(1, 0), (2, 4), (3, 8)]:
        tl.arrow(0, t, lane, t, color='t')
    for lane, t, l in [(1, 4, '1.4.0'), (2, 8, '1.5.0'), (3, 12, '1.6.0')]:
        tl.mark(lane, t, l, color=C['green_d'])
    tl.arrow(0, 5.5, 1, 6, color='k', label='fix → 1.4.1')
    tl.axis([0, 2, 4, 6, 8, 10, 12], unit=' wk')
    s.text(300, 166, 'A feature that misses the cut waits for the next train; the date does not move for it.', size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.2 apt chain
@fig('aptchain')
def _():
    s = Svg(600, 196, 'f81', 'How one signature protects every package in an apt repository: the key verifies InRelease, '
            'InRelease lists the hash of Packages, Packages lists the hash of each .deb. Hashes are from the experiment.')
    s.box(8, 20, 112, 54, 'signing key', ['example.gpg,', 'named by signed-by=', 'in sources.list'], kind='lock', size=6.2)
    s.box(150, 20, 136, 54, 'dists/stable/InRelease', ['clear-signed Release', 'SHA256: 48e762ef…', '  main/binary-amd64/Packages'], kind='work', size=6.2)
    s.box(316, 20, 132, 54, 'Packages', ['Package: framegrab', 'Version: 1.4.0-1', 'SHA256: 690c22f6…'], kind='work', size=6.2)
    s.box(478, 20, 114, 54, 'pool/…_amd64.deb', ['sha256 =', '690c22f6…', '(3 484 bytes)'], kind='run', size=6.2)
    for a, b in [(120, 150), (286, 316), (448, 478)]:
        s.line(a, 47, b, 47, C['teal'], 1.2, arrow='t')
    s.text(135, 88, 'verifies', size=6, fill=C['muted']); s.text(301, 88, 'hash of', size=6, fill=C['muted']); s.text(463, 88, 'hash of', size=6, fill=C['muted'])
    s.box(150, 110, 210, 44, 'one byte changed in InRelease', ['apt: BADSIG …, repository not updated,', 'old index files kept'], kind='bad', size=6.2)
    s.box(382, 110, 210, 44, 'one byte changed in the .deb', ['apt: Hash Sum mismatch,', 'package refused before dpkg runs'], kind='bad', size=6.2)
    s.text(300, 178, 'apt checks the chain, not each .deb’s own signature; rpm/dnf also check a signature inside each package.',
           size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.4 sigstore
@fig('sigstore')
def _():
    s = Svg(600, 208, 'f82', 'Keyless signing with Sigstore: an ephemeral key, a short-lived certificate from Fulcio bound to '
            'an OIDC identity, and a Rekor transparency-log entry that verifiers check later.')
    s.box(8, 70, 116, 60, 'release job', ['1 makes an ephemeral', 'key pair in memory', '4 signs the artifact'], kind='run', size=6.2)
    s.box(170, 8, 150, 52, 'Fulcio (CA)', ['2 checks the OIDC token', '3 issues a cert for the key,', 'valid ≈ 10 min, SAN = identity'], kind='work', size=6.2)
    s.box(170, 142, 150, 54, 'Rekor (transparency log)', ['5 append: hash, signature,', 'certificate; returns', 'signed inclusion proof'], kind='lock', size=6.2)
    s.box(380, 70, 210, 64, 'verifier (cosign verify …)', ['expected identity: …/release.yml@refs/tags/*', 'expected issuer: the CI’s OIDC issuer',
                                                           'cert chains to Fulcio root, log proof valid,', 'signature made while cert was valid'], kind='ok', size=6.2)
    s.line(124, 86, 170, 40, C['teal'], 1.0, arrow='t')
    s.line(124, 116, 170, 166, C['teal'], 1.0, arrow='t')
    s.line(320, 34, 380, 84, C['muted'], 0.9, arrow='a', dash='3 2')
    s.line(320, 168, 380, 122, C['muted'], 0.9, arrow='a', dash='3 2')
    s.text(66, 150, 'key discarded', size=6.2, fill=C['muted'])
    s.text(66, 160, 'after signing', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.5 TUF roles
@fig('tuf')
def _():
    s = Svg(600, 214, 'f83', 'The four TUF roles, how they sign each other, how often they expire and which attack each one stops.')
    s.box(220, 8, 160, 46, 'root', ['offline keys, threshold (e.g. 3 of 5)', 'names the keys of all roles · ~1 year'], kind='lock', size=6.1)
    roles = [(10, 'timestamp', ['online key, expires in ~1 day', 'hash of current snapshot'], 'stops freeze: a mirror', 'serving old metadata forever'),
             (205, 'snapshot', ['version of every targets file', 'expires in ~1 week'], 'stops mix-and-match of', 'metadata from different times'),
             (400, 'targets (+ delegations)', ['hash + length of each file', 'delegate paths to teams'], 'stops tampered or endless', 'downloads; limits key reach')]
    for x, t, r, a1, a2 in roles:
        s.box(x, 92, 190, 46, t, r, kind='work', size=6.1)
        s.line(300, 54, x + 95, 92, C['muted'], 0.9, arrow='a')
        s.text(x + 95, 154, a1, size=6.2, fill=C['green_d'])
        s.text(x + 95, 164, a2, size=6.2, fill=C['green_d'])
    s.line(200, 115, 205, 115, C['teal'], 1.0, arrow='t'); s.line(395, 115, 400, 115, C['teal'], 1.0, arrow='t')
    s.text(300, 188, 'Version numbers only grow, so a client rejects older metadata (rollback). Root rotation is signed by the old root,',
           size=6.3, fill=C['muted'])
    s.text(300, 199, 'so a compromised online key is replaced without touching devices by hand.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.2 deployment strategies
@fig('strategies')
def _():
    s = Svg(600, 268, 'f91', 'Five deployment strategies over four phases. Each square is one instance: dark for the old version, '
                            'teal for the new, red outline for not serving. The note says where user traffic goes.')
    O, N = C['navy_bg'], C['teal']
    rows = [
        ('recreate', [('oooo', 'all on old'), ('xxxx', 'downtime'), ('nnnn', 'all on new'), ('nnnn', '')]),
        ('rolling', [('oooo', 'all on old'), ('nooo', 'mixed, by share'), ('nnno', 'mixed'), ('nnnn', 'all on new')]),
        ('blue/green', [('oooo', 'blue serves'), ('oooo|nnnn', 'green warmed'), ('oooo|NNNN', 'switch to green'), ('nnnn', 'blue kept, then freed')]),
        ('canary', [('oooo', 'all on old'), ('oooo|n', '1–5 % to canary'), ('oooo|nn', 'compare metrics'), ('nnnn', 'promote')]),
        ('shadow', [('oooo', 'all on old'), ('oooo|s', 'copy of traffic,'), ('oooo|s', 'responses dropped'), ('oooo', 'decide, then deploy')])]
    x0, cw = 84, 128
    for j, h in enumerate(['phase 1', 'phase 2', 'phase 3', 'phase 4']):
        s.text(x0 + j * cw + 56, 12, h, size=6.6, fill=C['muted'], weight=600)
    for i, (name, phases) in enumerate(rows):
        y = 22 + i * 46
        s.text(8, y + 15, name, size=7, anchor='start', weight=600)
        for j, (pat, note) in enumerate(phases):
            x = x0 + j * cw
            k = 0
            for ch in pat:
                if ch == '|':
                    x += 6
                    continue
                fill = {'o': O, 'n': N, 'N': N, 'x': C['paper'], 's': C['amber_bg']}[ch]
                stroke = {'o': C['ink'], 'n': C['teal_d'], 'N': C['teal_d'], 'x': C['red'], 's': C['amber_d']}[ch]
                s.rect(x + k * 13, y + 4, 11, 16, fill, stroke, 0.9 if ch != 'x' else 1.2, rx=2)
                k += 1
            if note:
                s.text(x0 + j * cw + 2, y + 32, note, size=6.1, anchor='start', fill=C['muted'])
        s.line(8, y + 40, 592, y + 40, C['line'], 0.4)
    s.text(300, 260, 'Recreate is simplest and has downtime; blue/green costs double capacity; canary and shadow buy evidence before exposure.',
           size=6.3, fill=C['muted'])
    return s.render()


FIGS['roll-plot'] = dyn(600, 220, 'f92', 'Rolling update of ten replicas computed from the controls: ready old and new pods over time, '
                        'with the minimum serving capacity and the duration of the rollout.', 'ru-dyn')


# ---------------------------------------------------------------- 10.2 update types
@fig('updtypes')
def _():
    s = Svg(600, 250, 'f101', 'Three ways to update a Linux device. Image-based A/B writes a whole inactive slot; package-based '
            'updates change files in place; OSTree keeps a content-addressed object store and switches between deployments.')
    cols = [
        ('Image-based A/B', 'ok', ['slot A (running): rootfs 1.4.0', 'slot B: write full image 1.4.1', 'bootloader: try B once, then', 'commit or fall back to A'],
         ['atomic, identical to the tested', 'image; 2× storage; big downloads', 'unless delta (10.4)'], 'SWUpdate, RAUC, Mender,', 'Android A/B'),
        ('Package-based', 'bad', ['apt/opkg/dnf upgrade on the', 'running root file system', 'scripts run on the device', 'power cut = partial state'],
         ['small and flexible; every device', 'ends up a slightly different', 'combination nobody tested'], 'desktop/servers; avoid for', 'unattended fleets'),
        ('OSTree (file tree)', 'run', ['/ostree/repo: objects by hash', 'deployment = hard-link tree', 'new deployment built beside', 'old; boot entry switched'],
         ['atomic, file-level dedup and', 'deltas, one partition; less', 'isolation than two slots'], 'Fedora CoreOS/IoT, Flatpak,', 'Torizon, Automotive Grade Linux')]
    for i, (t, k, how, props, w1, w2) in enumerate(cols):
        x = 8 + i * 198
        s.text(x + 92, 14, t, size=7.6, weight=600)
        s.box(x, 22, 184, 70, 'how it works', how, kind=k, size=6.2)
        s.box(x, 100, 184, 54, 'properties', props, kind='idle', size=6.2)
        s.text(x + 92, 172, w1, size=6.3, fill=C['muted'])
        s.text(x + 92, 182, w2, size=6.3, fill=C['muted'])
    s.text(300, 210, 'All three need the same outer guarantees: a signed update, a health check after boot, and a way back.',
           size=6.5)
    s.text(300, 222, 'Production-integration 7.3 walks the A/B sequence with boot counters step by step.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 10.4 delta sizes (log scale)
@fig('delta')
def _():
    import math
    s = Svg(600, 196, 'f102', 'Download size of one update of a 69 MB root file system (patch release of one library plus a '
            'rebuilt application), log scale, measured in the experiment.')
    rows = [('full image (squashfs, zstd)', 19.40, 'bad'), ('bsdiff of the two compressed images', 2.99, 'work'),
            ('changed files only (zstd -19)', 2.48, 'work'), ('zstd --patch-from, uncompressed images', 0.20, 'ok'),
            ('bsdiff, uncompressed images', 0.053, 'ok')]
    x0, x1 = 210, 560
    lo, hi = math.log10(0.01), math.log10(100)
    X = lambda v: x0 + (math.log10(v) - lo) / (hi - lo) * (x1 - x0)
    for t in [0.01, 0.1, 1, 10, 100]:
        s.line(X(t), 12, X(t), 150, C['line'], 0.5, dash='2 3')
        s.text(X(t), 162, (f'{t:g} MB'), size=6.2, fill=C['muted'])
    fills = {'bad': (C['red_bg'], C['red']), 'work': (C['amber_bg'], C['amber_d']), 'ok': (C['green_bg'], C['green_d'])}
    for i, (l, v, k) in enumerate(rows):
        y = 16 + i * 27
        s.text(x0 - 6, y + 12, l, size=6.5, anchor='end')
        f, st = fills[k]
        s.rect(x0, y + 2, X(v) - x0, 16, f, st, 0.9, rx=2)
        s.text(X(v) + 4, y + 13, f'{v:.2f} MB' if v >= 0.1 else '53 KB', size=6.4, anchor='start', weight=600)
    s.text(300, 182, 'Compression hides similarity: diff the uncompressed content, then compress the patch.', size=6.5, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 10.5 Uptane
@fig('uptane')
def _():
    s = Svg(600, 236, 'f103', 'Uptane: an image repository says which images are valid, a director repository says what this '
            'vehicle should install; the primary ECU verifies both and distributes images to secondaries.')
    s.text(10, 12, 'OEM back end', size=7.2, weight=600, anchor='start')
    s.box(10, 20, 136, 66, 'image repository', ['TUF roles, offline keys', 'all valid images:', 'hashes, sizes, hardware IDs'], kind='lock', size=6.1)
    s.box(156, 20, 136, 66, 'director repository', ['online keys', 'per vehicle: install X on', 'ECU 7 and Y on ECU 3'], kind='work', size=6.1)
    s.box(80, 98, 146, 26, 'inventory: what each car reports', [], kind='idle', size=6.1)
    s.line(153, 98, 224, 86, C['muted'], 0.8, arrow='a')
    s.text(450, 12, 'vehicle', size=7.2, weight=600)
    s.rect(310, 18, 282, 210, C['grey_bg'], C['line'], 0.8)
    s.box(322, 28, 258, 52, 'primary ECU (telematics or gateway)', ['full verification: director metadata must match', 'image-repo metadata; downloads images; sends', 'signed version report back'], kind='run', size=6.1)
    secs = [(322, 'camera box', 'full verification'), (408, 'brake ECU', 'full verification'), (494, 'small MCU', 'partial: director')]
    for x, t, r in secs:
        s.box(x, 120, 80, 40, t, ['secondary', r], kind='ok' if 'full' in r else 'idle', size=5.9)
        s.line(450, 80, x + 40, 120, C['teal'], 0.9, arrow='t')
    s.path('M124 20 C170 2 300 2 340 28', C['teal'], 1.0, arrow='t')
    s.line(292, 62, 322, 62, C['teal'], 1.0, arrow='t')
    s.text(450, 182, 'A compromised director can only pick among images', size=6.2)
    s.text(450, 192, 'the offline-signed image repository allows; a stolen', size=6.2)
    s.text(450, 202, 'image-repo key alone cannot target a vehicle.', size=6.2)
    s.text(150, 150, 'Uptane is TUF plus: two repositories,', size=6.2, fill=C['muted'])
    s.text(150, 160, 'per-ECU targets, vehicle version manifests,', size=6.2, fill=C['muted'])
    s.text(150, 170, 'and verification on ECUs that cannot do', size=6.2, fill=C['muted'])
    s.text(150, 180, 'everything themselves.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 10.6 fleet phases
@fig('fleet')
def _():
    s = Svg(600, 200, 'f104', 'A phased fleet rollout of camera-box release 1.4.1: share of the fleet over days, with a health '
            'gate before every widening step and a halt that keeps the rest of the fleet on 1.4.0.')
    x0, x1, y0, y1 = 60, 590, 20, 150
    days = 21
    X = lambda d: x0 + d / days * (x1 - x0)
    import math
    Y = lambda p: y1 - (math.log10(max(p, 0.01)) + 2) / 4 * (y1 - y0)   # 0.01 % .. 100 %
    for p in [0.01, 0.1, 1, 10, 100]:
        s.line(x0, Y(p), x1, Y(p), C['line'], 0.5, dash='2 3')
        s.text(x0 - 4, Y(p) + 2, f'{p:g} %', size=6, anchor='end', fill=C['muted'])
    for d in [0, 7, 14, 21]:
        s.text(X(d), y1 + 12, f'day {d}', size=6.2, fill=C['muted'])
    steps = [(0, 0.05, 'engineering fleet'), (3, 1, '1 %'), (7, 10, '10 %'), (12, 50, '50 %'), (16, 100, '100 %')]
    pts = []
    for i, (d, p, l) in enumerate(steps):
        nd = steps[i + 1][0] if i + 1 < len(steps) else days
        pts += [f'{X(d):.1f},{Y(p):.1f}', f'{X(nd):.1f},{Y(p):.1f}']
        s.text(X(d) + 3, Y(p) - 4, l, size=6.2, anchor='start', weight=600)
        if i:
            s.line(X(d), y0, X(d), y1, C['amber'], 0.8, dash='3 2')
            s.text(X(d), y1 + 22, 'gate', size=6, fill=C['amber_d'])
    s.path('M' + ' L'.join(pts), C['teal'], 1.6)
    s.text(325, 194, 'Gates check install success, rollbacks, boot health and crash rates against the old version before widening.',
           size=6.3, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
