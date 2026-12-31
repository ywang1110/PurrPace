// Blurs what is behind a transparent window, but only inside a shape: Electron itself can only blur a whole rectangle.
// cut(getNativeWindowHandle(), png): the opaque part of the picture, stretched over the window, is where the frosted glass goes.
#import <AppKit/AppKit.h>
#include <node_api.h>

static NSString *const NAME = @"purrpace.glass";

static napi_value Cut(napi_env env, napi_callback_info info) {
  size_t n = 2, len = 0, size = 0; napi_value a[2], out; void *data = nullptr, *png = nullptr; bool one = false, two = false, done = false;
  napi_get_cb_info(env, info, &n, a, nullptr, nullptr);
  if (n == 2 && napi_is_buffer(env, a[0], &one) == napi_ok && one && napi_is_buffer(env, a[1], &two) == napi_ok && two) {
    napi_get_buffer_info(env, a[0], &data, &len); napi_get_buffer_info(env, a[1], &png, &size);
    NSImage *mask = len >= sizeof(void *) ? [[NSImage alloc] initWithData:[NSData dataWithBytes:png length:size]] : nil;
    if (mask) {
      NSView *root = (__bridge NSView *)*reinterpret_cast<void **>(data); NSVisualEffectView *v = nil;
      for (NSView *s in root.subviews) if ([s.identifier isEqualToString:NAME]) v = (NSVisualEffectView *)s;
      if (!v) {
        v = [[NSVisualEffectView alloc] initWithFrame:root.bounds]; v.identifier = NAME;
        v.blendingMode = NSVisualEffectBlendingModeBehindWindow; v.state = NSVisualEffectStateActive; v.material = NSVisualEffectMaterialHUDWindow;
        v.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable; [root addSubview:v positioned:NSWindowBelow relativeTo:nil];
      }
      v.frame = root.bounds; mask.size = root.bounds.size; v.maskImage = mask; done = true;
    }
  }
  napi_get_boolean(env, done, &out); return out;
}

NAPI_MODULE_INIT() { napi_value f; napi_create_function(env, "cut", NAPI_AUTO_LENGTH, Cut, nullptr, &f); napi_set_named_property(env, exports, "cut", f); return exports; }
