/* Minimal surround-view renderer on OpenGL ES 3.0 (EGL surfaceless, Mesa). Four NV12 frames -> remap meshes -> one image.
 * Real product: the two plane textures come from an EGLImage import; here they are uploaded, the rest is the same.
 * gcc -O2 sv_gles.c -o sv_gles -lEGL -lGLESv2 -lm ; used by render.py */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CW 1920
#define CH 1536
#define PITCH 2048
static const char *VS_WARP = "#version 300 es\nlayout(location=0) in vec3 pos; layout(location=1) in vec2 uv; layout(location=2) in float w;\n"
  "uniform mat4 mvp; out highp vec2 vUv; out mediump float vW; void main(){ vUv=uv; vW=w; gl_Position=mvp*vec4(pos,1.0); }";
static const char *FS_WARP = "#version 300 es\nprecision mediump float; uniform sampler2D yTex, uvTex; uniform vec3 gain; uniform float wire;\n"
  "in highp vec2 vUv; in float vW; out vec4 o;\n"
  "void main(){ float y=texture(yTex,vUv).r; vec2 c=texture(uvTex,vUv).rg-vec2(128.0/255.0);\n"
  " vec3 rgb=vec3(y+1.5748*c.y, y-0.1873*c.x-0.4681*c.y, y+1.8556*c.x); o=vec4(clamp(rgb,0.0,1.0)*gain*vW, vW); }";
static const char *VS_CAR = "#version 300 es\nlayout(location=0) in vec3 pos; layout(location=1) in vec3 n; layout(location=2) in vec4 mat;\n"
  "uniform mat4 mvp; out highp vec3 P; out vec3 N; out vec4 M; void main(){ P=pos; N=n; M=mat; gl_Position=mvp*vec4(pos,1.0);} ";
static const char *FS_CAR = "#version 300 es\nprecision highp float; in vec3 P; in vec3 N; in vec4 M; uniform vec3 eye; uniform int mode; out vec4 o;\n"
  "vec3 sky(vec3 d,float r){ float t=smoothstep(-0.15-r,0.15+r,d.z); return mix(vec3(0.10,0.10,0.11), mix(vec3(0.75,0.80,0.88),vec3(0.30,0.45,0.75),clamp(d.z,0.0,1.0)), t);} \n"
  "void main(){ if(M.a<0.0){ o=vec4(M.rgb,-M.a); return; } vec3 n=normalize(N), v=normalize(eye-P), l=normalize(vec3(0.3,0.5,0.8)), h=normalize(l+v);\n"
  " float r=M.a, a=r*r, nl=max(dot(n,l),0.0), nv=max(dot(n,v),1e-3), nh=max(dot(n,h),0.0), vh=max(dot(v,h),0.0);\n"
  " float D=a*a/(3.14159*pow(nh*nh*(a*a-1.0)+1.0,2.0)); float k=(r+1.0)*(r+1.0)/8.0; float V=1.0/(4.0*(nl*(1.0-k)+k)*(nv*(1.0-k)+k));\n"
  " float F=0.04+0.96*pow(1.0-vh,5.0), Fv=0.04+(1.0-0.04)*pow(1.0-nv,5.0)*(1.0-0.6*r);\n"
  " vec3 diff=M.rgb*(nl*1.6/1.0*0.8+sky(n,0.8)*0.7), spec=vec3(D*V*F)*nl*2.5, refl=sky(reflect(-v,n),r*0.6)*Fv;\n"
  " vec3 c = mode==0? M.rgb : mode==1? diff : diff+spec+refl; c=c/(1.0+0.15*c); o=vec4(pow(clamp(c,0.0,1.0),vec3(1.0/2.2)),1.0);} ";
static GLuint prog(const char *v, const char *f) {
  GLuint p = glCreateProgram(); const char *s[2] = {v, f}; GLenum t[2] = {GL_VERTEX_SHADER, GL_FRAGMENT_SHADER};
  for (int i = 0; i < 2; i++) { GLuint h = glCreateShader(t[i]); glShaderSource(h, 1, &s[i], 0); glCompileShader(h);
    GLint ok; glGetShaderiv(h, GL_COMPILE_STATUS, &ok); if (!ok) { char l[2000]; glGetShaderInfoLog(h, 2000, 0, l); fprintf(stderr, "%s\n", l); exit(1); } glAttachShader(p, h); }
  glLinkProgram(p); return p; }
static void *slurp(const char *p, long *n) { FILE *f = fopen(p, "rb"); if (!f) { perror(p); exit(1); } fseek(f, 0, 2); *n = ftell(f); rewind(f); void *b = malloc(*n); if (fread(b, 1, *n, f) != (size_t)*n) exit(1); fclose(f); return b; }
static void draw(const void *vtx, long nv, int stride, const int *off, const int *cnt, int na, const unsigned *idx, long ni) {
  GLuint vao, b[2]; glGenVertexArrays(1, &vao); glBindVertexArray(vao); glGenBuffers(2, b);
  glBindBuffer(GL_ARRAY_BUFFER, b[0]); glBufferData(GL_ARRAY_BUFFER, nv * stride, vtx, GL_STATIC_DRAW);
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, ni * 4, idx, GL_STATIC_DRAW);
  for (int i = 0; i < na; i++) { glEnableVertexAttribArray(i); glVertexAttribPointer(i, cnt[i], GL_FLOAT, 0, stride, (void *)(long)off[i]); }
  glDrawElements(GL_TRIANGLES, ni, GL_UNSIGNED_INT, 0); }
/* job file: int32 W,H,msaa,mode; float mvp[16], eye[3], gain[12]; 4x {int32 nv,ni; float v[nv*6]; uint32 i[ni]}; car {nv,ni; v[nv*10]; i} */
int main(int c, char **a) {
  PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (void *)eglGetProcAddress("eglGetPlatformDisplayEXT");
  EGLDisplay d = gpd(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, 0); eglInitialize(d, 0, 0); eglBindAPI(EGL_OPENGL_ES_API);
  EGLint ca[] = {EGL_SURFACE_TYPE, 0, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE}, n; EGLConfig cfg; eglChooseConfig(d, ca, &cfg, 1, &n);
  EGLint xa[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_NONE}; EGLContext x = eglCreateContext(d, cfg, 0, xa); if (!eglMakeCurrent(d, 0, 0, x)) { puts("no context"); return 1; }
  if (c < 4) { printf("%s | %s | EGL %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION), eglQueryString(d, EGL_VERSION)); return 0; }
  long sz; char *job = slurp(a[2], &sz); int *hd = (int *)job; int W = hd[0], Hh = hd[1], ms = hd[2], mode = hd[3]; float *f = (float *)(hd + 4); int *p = (int *)(f + 31);
  const char *nm[4] = {"front", "left", "rear", "right"}; GLuint tex[8]; glGenTextures(8, tex);
  for (int i = 0; i < 4; i++) { char fn[500]; snprintf(fn, 500, "%s/%s.nv12", a[1], nm[i]); unsigned char *b = slurp(fn, &sz);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    for (int k = 0; k < 2; k++) { glBindTexture(GL_TEXTURE_2D, tex[2 * i + k]); glPixelStorei(GL_UNPACK_ROW_LENGTH, k ? PITCH / 2 : PITCH);
      glTexImage2D(GL_TEXTURE_2D, 0, k ? GL_RG8 : GL_R8, k ? CW / 2 : CW, k ? CH / 2 : CH, 0, k ? GL_RG : GL_RED, GL_UNSIGNED_BYTE, b + (k ? PITCH * CH : 0));
      glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
      glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE); } free(b); }
  GLuint fb[2], rb[3]; glGenFramebuffers(2, fb); glGenRenderbuffers(3, rb);
  glBindFramebuffer(GL_FRAMEBUFFER, fb[0]);
  glBindRenderbuffer(GL_RENDERBUFFER, rb[0]); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, GL_RGBA8, W, Hh); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, rb[0]);
  glBindRenderbuffer(GL_RENDERBUFFER, rb[1]); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, GL_DEPTH_COMPONENT24, W, Hh); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, rb[1]);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { puts("fbo"); return 1; }
  glViewport(0, 0, W, Hh); glClearColor(0.05f, 0.06f, 0.08f, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
  GLuint pw = prog(VS_WARP, FS_WARP), pc = prog(VS_CAR, FS_CAR);
  glUseProgram(pw); glUniformMatrix4fv(glGetUniformLocation(pw, "mvp"), 1, 0, f); glUniform1i(glGetUniformLocation(pw, "yTex"), 0); glUniform1i(glGetUniformLocation(pw, "uvTex"), 1);
  /* surface: additive weights that sum to one. First black out the background under the surface, then add the four cameras. */
  int o1[] = {0, 12, 20}, c1[] = {3, 2, 1}; int *q = p;
  glEnable(GL_BLEND); glBlendFunc(GL_ZERO, GL_ONE_MINUS_SRC_ALPHA);
  for (int pass = 0; pass < 2; pass++) { q = p; if (pass) glBlendFunc(GL_ONE, GL_ONE);
    for (int i = 0; i < 4; i++) { int nv = q[0], ni = q[1]; float *v = (float *)(q + 2); unsigned *ix = (unsigned *)(v + nv * 6); q = (int *)(ix + ni);
      if (!pass) continue;
      glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, tex[2 * i]); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, tex[2 * i + 1]);
      glUniform3fv(glGetUniformLocation(pw, "gain"), 1, f + 19 + 3 * i); if (nv) draw(v, nv, 24, o1, c1, 3, ix, ni); } }
  int nv = q[0], ni = q[1];
  if (nv) { int o2[] = {0, 12, 24}, c2[] = {3, 3, 4}; float *v = (float *)(q + 2);
    glEnable(GL_DEPTH_TEST); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glUseProgram(pc); glUniformMatrix4fv(glGetUniformLocation(pc, "mvp"), 1, 0, f);
    glUniform3fv(glGetUniformLocation(pc, "eye"), 1, f + 16); glUniform1i(glGetUniformLocation(pc, "mode"), mode); draw(v, nv, 40, o2, c2, 3, (unsigned *)(v + nv * 10), ni); }
  glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb[1]); glBindRenderbuffer(GL_RENDERBUFFER, rb[2]); glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, W, Hh); glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, rb[2]);
  glBlitFramebuffer(0, 0, W, Hh, 0, 0, W, Hh, GL_COLOR_BUFFER_BIT, GL_NEAREST); glBindFramebuffer(GL_FRAMEBUFFER, fb[1]);
  unsigned char *px = malloc(W * Hh * 4); glReadPixels(0, 0, W, Hh, GL_RGBA, GL_UNSIGNED_BYTE, px); GLenum e = glGetError(); if (e) { printf("GL error %x\n", e); return 1; }
  FILE *o = fopen(a[3], "wb"); fprintf(o, "P6 %d %d 255\n", W, Hh); for (int y = Hh - 1; y >= 0; y--) for (int i = 0; i < W; i++) fwrite(px + (y * W + i) * 4, 1, 3, o); fclose(o); return 0; }
