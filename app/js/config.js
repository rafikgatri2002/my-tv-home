// my-tv-home — runtime config (edited on device via the settings overlay later).
// Kept as a JS file (not JSON) so it loads over file:// in the WebView without fetch.
window.TVHOME_CONFIG = {
  weather: { city: "Tunis", lat: 36.8065, lon: 10.1815, tz: "Africa/Tunis", units: "celsius" },
  locale:  { lang: "fr", hour24: true, dateLocale: "fr-FR", timeZone: "Africa/Tunis" },

  // Curated, offline-cached photography. Order = default rotation.
  backgrounds: [
    { file: "assets/backgrounds/bg-1018.jpg", title: "Quiraing, Isle of Skye" },
    { file: "assets/backgrounds/bg-1043.jpg", title: "Yosemite Valley" },
    { file: "assets/backgrounds/bg-1039.jpg", title: "Salt Creek Falls" },
    { file: "assets/backgrounds/bg-1015.jpg", title: "Lysefjord, Norway" }
  ],

  // Verified installed apps (ADB leanback launch activities). Reorderable later.
  apps: [
    { id: "netflix", name: "Netflix",      package: "com.netflix.ninja",                  mark: "N",   tint: "#E50914" },
    { id: "youtube", name: "YouTube",      package: "com.google.android.youtube.tv",      mark: "▶", tint: "#FF4D4D" },
    { id: "prime",   name: "Prime Video",  package: "com.amazon.amazonvideo.livingroom",  mark: "Pv",  tint: "#2AA3E0" },
    { id: "shahid",  name: "Shahid",       package: "net.mbc.shahidTV",                   mark: "Sh",  tint: "#2FD3B6" },
    { id: "spotify", name: "Spotify",      package: "com.spotify.tv.android",             mark: "♪", tint: "#1DB954" },
    { id: "zee5",    name: "Zee5",         package: "com.graymatrix.did",                 mark: "Z5",  tint: "#9B5DE5" },
    { id: "iptv",    name: "AV IPTV",      package: "com.iptvav.av_iptv",                 mark: "TV",  tint: "#5B8DEF" },
    { id: "tcltv",   name: "TCL Channel",  package: "com.tcl.tv",                         mark: "tcl", tint: "#F15BB5" }
  ]
};
