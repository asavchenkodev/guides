/* Luminance histogram with an OpenGL ES 3.1 compute shader (chapter 20 of gles-surround-view).
   Runs headless on any EGL driver with EGL_MESA_platform_surfaceless or a default display (Mesa llvmpipe here).
   Build: cc -O2 hist_gles.c -lEGL -lGLESv2 -o /tmp/hist_gles && /tmp/hist_gles */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl31.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *CS =
"#version 310 es\n"
"layout(local_size_x = 16, local_size_y = 16) in;\n"
"layout(binding = 0) uniform highp sampler2D luma;  // Y plane; ES 3.1 images have no r8 format, so sample it\n"
"layout(std430, binding = 1) buffer Hist { uint bins[256]; };\n"
"shared uint local_bins[256];\n"
"void main() {\n"
"  uint i = gl_LocalInvocationIndex;            // 0..255: one bin per invocation\n"
"  local_bins[i] = 0u;\n"
"  barrier();                                   // all bins cleared before anyone adds\n"
"  ivec2 p = ivec2(gl_GlobalInvocationID.xy);\n"
"  if (all(lessThan(p, textureSize(luma, 0)))) {\n"
"    uint y = uint(texelFetch(luma, p, 0).r * 255.0 + 0.5);\n"
"    atomicAdd(local_bins[y], 1u);              // cheap: on-chip shared memory\n"
"  }\n"
"  barrier();                                   // all adds done before the merge\n"
"  if (local_bins[i] != 0u) atomicAdd(bins[i], local_bins[i]);  // one global atomic per bin\n"
"}\n";

int main(void) {
    EGLDisplay d = EGL_NO_DISPLAY;
    PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    if (gpd) d = gpd(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL);
    if (d == EGL_NO_DISPLAY) d = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint maj, min;
    if (!eglInitialize(d, &maj, &min)) { puts("eglInitialize failed"); return 1; }
    eglBindAPI(EGL_OPENGL_ES_API);
    EGLint ca[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE};
    EGLConfig cfg; EGLint n = 0;
    eglChooseConfig(d, ca, &cfg, 1, &n);
    EGLint xa[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_CONTEXT_MINOR_VERSION, 1, EGL_NONE};
    EGLContext c = eglCreateContext(d, n ? cfg : NULL, EGL_NO_CONTEXT, xa);
    if (c == EGL_NO_CONTEXT || !eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, c)) { puts("context failed"); return 1; }
    printf("EGL %d.%d, %s / %s\n", maj, min, glGetString(GL_RENDERER), glGetString(GL_VERSION));
    GLint wg[3], inv;
    for (int k = 0; k < 3; k++) glGetIntegeri_v(GL_MAX_COMPUTE_WORK_GROUP_SIZE, k, &wg[k]);
    glGetIntegerv(GL_MAX_COMPUTE_WORK_GROUP_INVOCATIONS, &inv);
    printf("max work group size %d x %d x %d, max invocations %d\n", wg[0], wg[1], wg[2], inv);

    /* (first version used layout(r8) image2D: "unrecognized layout identifier r8" - not an ES 3.1 image format) */
    /* a synthetic 1280x720 luma frame: horizontal ramp, so the histogram is known */
    const int W = 1280, H = 720;
    unsigned char *img = malloc(W * H);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) img[y * W + x] = (unsigned char)(x * 256 / W);
    GLuint tex; glGenTextures(1, &tex); glBindTexture(GL_TEXTURE_2D, tex);
    glTexStorage2D(GL_TEXTURE_2D, 1, GL_R8, W, H);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RED, GL_UNSIGNED_BYTE, img);
    GLuint ssbo; glGenBuffers(1, &ssbo);
    glBindBuffer(GL_SHADER_STORAGE_BUFFER, ssbo);
    unsigned zero[256] = {0};
    glBufferData(GL_SHADER_STORAGE_BUFFER, sizeof zero, zero, GL_DYNAMIC_READ);

    GLuint sh = glCreateShader(GL_COMPUTE_SHADER);
    glShaderSource(sh, 1, &CS, NULL); glCompileShader(sh);
    GLint ok; glGetShaderiv(sh, GL_COMPILE_STATUS, &ok);
    if (!ok) { char log[2048]; glGetShaderInfoLog(sh, sizeof log, NULL, log); puts(log); return 1; }
    GLuint prog = glCreateProgram(); glAttachShader(prog, sh); glLinkProgram(prog);
    glUseProgram(prog);
    glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, tex);
    glBindBufferBase(GL_SHADER_STORAGE_BUFFER, 1, ssbo);
    glDispatchCompute((W + 15) / 16, (H + 15) / 16, 1);           /* 80 x 45 work groups */
    glMemoryBarrier(GL_BUFFER_UPDATE_BARRIER_BIT);                 /* make SSBO writes visible to the read-back */
    unsigned *bins = glMapBufferRange(GL_SHADER_STORAGE_BUFFER, 0, sizeof zero, GL_MAP_READ_BIT);
    unsigned long total = 0; int wrong = 0;
    for (int b = 0; b < 256; b++) { total += bins[b]; if (bins[b] != (unsigned)(W / 256 * H)) wrong++; }
    printf("dispatch %d x %d groups of 16x16; total %lu pixels (expected %d), bins != %d: %d\n",
           (W + 15) / 16, (H + 15) / 16, total, W * H, W / 256 * H, wrong);
    glUnmapBuffer(GL_SHADER_STORAGE_BUFFER);
    return wrong != 0;
}
