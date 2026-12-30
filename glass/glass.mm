// Puts the Mac's own glass behind a transparent window, cut to a round shape.
// add(getNativeWindowHandle(), radius) returns 2 for Liquid Glass (macOS 26 and later), 1 for a blur of what is behind the window, 0 for neither.
// An optional third argument tries another NSVisualEffectMaterial for the blur; the default is the clearest one.
#import <AppKit/AppKit.h>
#include <node_api.h>

static NSImage *roundMask(CGFloat r) {
  NSImage *m = [NSImage imageWithSize:NSMakeSize(2 * r + 1, 2 * r + 1) flipped:NO drawingHandler:^BOOL(NSRect b) {
    [[NSColor blackColor] set]; [[NSBezierPath bezierPathWithRoundedRect:b xRadius:r yRadius:r] fill]; return YES; }];
  m.capInsets = NSEdgeInsetsMake(r, r, r, r); m.resizingMode = NSImageResizingModeStretch;
  return m;
}

static napi_value Add(napi_env env, napi_callback_info info) {
  size_t n = 3, len = 0; napi_value a[3], out; void *data = nullptr; double r = 0; int32_t mat = NSVisualEffectMaterialHUDWindow, kind = 0; bool buffer = false;
  napi_get_cb_info(env, info, &n, a, nullptr, nullptr);
  if (n >= 2 && napi_is_buffer(env, a[0], &buffer) == napi_ok && buffer && napi_get_buffer_info(env, a[0], &data, &len) == napi_ok && len >= sizeof(void *) && napi_get_value_double(env, a[1], &r) == napi_ok) {
    if (n > 2) napi_get_value_int32(env, a[2], &mat);
    NSView *root = (__bridge NSView *)*reinterpret_cast<void **>(data), *back = nil;
    if (@available(macOS 26.0, *)) {
      NSGlassEffectView *g = [[NSGlassEffectView alloc] initWithFrame:root.bounds]; g.cornerRadius = r; back = g; kind = 2;
    } else {
      NSVisualEffectView *v = [[NSVisualEffectView alloc] initWithFrame:root.bounds];
      v.blendingMode = NSVisualEffectBlendingModeBehindWindow; v.state = NSVisualEffectStateActive; v.material = (NSVisualEffectMaterial)mat; v.maskImage = roundMask(r); back = v; kind = 1;
    }
    back.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    [root addSubview:back positioned:NSWindowBelow relativeTo:nil];
  }
  napi_create_int32(env, kind, &out); return out;
}

NAPI_MODULE_INIT() { napi_value f; napi_create_function(env, "add", NAPI_AUTO_LENGTH, Add, nullptr, &f); napi_set_named_property(env, exports, "add", f); return exports; }
