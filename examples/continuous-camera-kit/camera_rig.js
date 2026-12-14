/**
 * Continuous Camera Rig — Pure deterministic camera & continuity math primitives.
 * Works identically in Remotion, HyperFrames, HTML+GSAP, Canvas, and Playwright frame capture
 * (UMD global `window.CameraRig` when loaded via <script>, or ES module exports).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.CameraRig = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  function clamp01(x) {
    return x <= 0 ? 0 : x >= 1 ? 1 : x;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  /** Normalized local progress [0..1] inside [t0, t1]. */
  function seg(t, t0, t1) {
    if (t1 <= t0) return t >= t1 ? 1 : 0;
    return clamp01((t - t0) / (t1 - t0));
  }

  /** Steep cinematic deceleration approximating cubic-bezier(0.16, 1, 0.3, 1). */
  function easeExpoOut(p) {
    p = clamp01(p);
    return p >= 1 ? 1 : 1 - Math.pow(2, -10 * p);
  }

  function easeInOutCubic(p) {
    p = clamp01(p);
    return p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
  }

  function easeInOutQuint(p) {
    p = clamp01(p);
    return p < 0.5 ? 16 * p * p * p * p * p : 1 - Math.pow(-2 * p + 2, 5) / 2;
  }

  /** True optical dolly zoom in logarithmic space so apparent speed is constant. */
  function logZoom(z0, z1, p) {
    const a = Math.log(Math.max(1e-4, z0));
    const b = Math.log(Math.max(1e-4, z1));
    return Math.exp(lerp(a, b, clamp01(p)));
  }

  /** Project world-space point (wx, wy) onto screen viewport using camera state {x, y, zoom}. */
  function worldToScreen(wx, wy, cam, vw, vh) {
    return {
      x: (wx - cam.x) * cam.zoom + vw * 0.5,
      y: (wy - cam.y) * cam.zoom + vh * 0.5,
    };
  }

  /**
   * Inverse-scale compensation so labels stay legible and crisp during 1x -> 6x zooms
   * without blowing up linearly or jittering under browser GPU rasterization.
   */
  function inverseLabelScale(zoom, exponent) {
    const exp = exponent === undefined ? 0.35 : exponent;
    return Math.pow(Math.max(0.2, zoom), exp);
  }

  /**
   * Selective Depth-of-Field blur/fade for non-hero background dots during push-in.
   * Hero nodes keep blur=0 while background elements smoothly dissolve out of focus.
   */
  function selectiveDof(zoom, startZoom, endZoom, maxBlurPx) {
    const maxB = maxBlurPx === undefined ? 14 : maxBlurPx;
    const p = clamp01((zoom - startZoom) / Math.max(1e-4, endZoom - startZoom));
    return {
      blurPx: p * maxB,
      opacity: 1 - p * 0.92,
    };
  }

  /**
   * Tight crossfade curve for LOD proxy swapping (dot <-> 3D icon <-> 1:1 core vector disc).
   * Prevents prolonged ghost double-vision by snapping inside a narrow window [center - w/2, center + w/2].
   */
  function lodSwap(p, center, width) {
    const c = center === undefined ? 0.55 : center;
    const w = width === undefined ? 0.18 : width;
    const k = clamp01((p - (c - w * 0.5)) / Math.max(1e-4, w));
    const smooth = k * k * (3 - 2 * k);
    return {
      oldOpacity: 1 - smooth,
      newOpacity: smooth,
      swapped: k >= 0.5,
    };
  }

  /** Quadratic Bezier arc for 2.5D cutout layer peel-off (arcLiftY < 0 arcs upward). */
  function arcPoint(x0, y0, x1, y1, arcLiftY, p) {
    const u = clamp01(p);
    const inv = 1 - u;
    const cx = (x0 + x1) * 0.5;
    const cy = Math.min(y0, y1) + arcLiftY;
    return {
      x: inv * inv * x0 + 2 * inv * u * cx + u * u * x1,
      y: inv * inv * y0 + 2 * inv * u * cy + u * u * y1,
    };
  }

  /**
   * Dynamic elevation drop-shadow: tight & subtle when resting on surface (lift=0),
   * deeper, wider, and softer while flying over a Polaroid border (lift=1).
   */
  function elevationShadow(lift01, isFilter) {
    const l = clamp01(lift01);
    const dy = lerp(4, 28, l).toFixed(1);
    const blur = lerp(8, 36, l).toFixed(1);
    const alpha = lerp(0.14, 0.30, l).toFixed(3);
    if (isFilter) {
      return `drop-shadow(0px ${dy}px ${blur}px rgba(20, 18, 15, ${alpha}))`;
    }
    const spread = lerp(-1, -4, l).toFixed(1);
    return `0px ${dy}px ${blur}px ${spread}px rgba(20, 18, 15, ${alpha})`;
  }

  /**
   * Evaluate piecewise camera keyframes: [{t, x, y, zoom, ease?}, ...]
   * Uses log-space zoom interpolation between every pair of keyframes.
   */
  function evalCameraTrack(keyframes, t) {
    if (!keyframes.length) return { x: 0, y: 0, zoom: 1 };
    if (t <= keyframes[0].t) {
      const k = keyframes[0];
      return { x: k.x, y: k.y, zoom: k.zoom };
    }
    for (let i = 0; i < keyframes.length - 1; i++) {
      const a = keyframes[i];
      const b = keyframes[i + 1];
      if (t <= b.t) {
        const raw = seg(t, a.t, b.t);
        const fn = b.ease || easeInOutCubic;
        const p = fn(raw);
        return {
          x: lerp(a.x, b.x, p),
          y: lerp(a.y, b.y, p),
          zoom: logZoom(a.zoom, b.zoom, p),
        };
      }
    }
    const last = keyframes[keyframes.length - 1];
    return { x: last.x, y: last.y, zoom: last.zoom };
  }

  /** Deterministic PRNG (Mulberry32) so procedural scatter plots never jitter across frames. */
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  return {
    clamp01,
    lerp,
    seg,
    easeExpoOut,
    easeInOutCubic,
    easeInOutQuint,
    logZoom,
    worldToScreen,
    inverseLabelScale,
    selectiveDof,
    lodSwap,
    arcPoint,
    elevationShadow,
    evalCameraTrack,
    mulberry32,
  };
});
