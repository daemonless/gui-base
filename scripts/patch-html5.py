from pathlib import Path

p = Path("/usr/local/share/xpra/www/index.html")
s = p.read_text()

# Fix upstream xpra-html5 bug: #sound_button click handler sets
# audio_state="waiting" before _sound_start_receiving() creates this.audio,
# causing _audio_start_stream() to return early without calling audio.play()
# inside the user gesture after a refresh or reconnect.
old_click = """          } else {
            client.on_audio_state_change("waiting", "user action");
            client._audio_start_stream();
            client._sound_start_receiving();
          }"""

new_click = """          } else {
            client._sound_start_receiving();
            client._audio_start_stream();
          }"""

# On xpra-html5 v20 (quarterly), #sound_button sets audio_state="waiting"
# before creating this.audio. On v22+ (latest), upstream fixed this via
# client.user_start_audio(). Fail loudly if neither pattern is present.
if old_click in s:
    s = s.replace(old_click, new_click, 1)
else:
    assert "client.user_start_audio()" in s, (
        "Neither legacy #sound_button click block nor client.user_start_audio() found in index.html"
    )

# Auto-unmute on first post-connect click/keydown and resume paused audio
# after a page refresh, while respecting manual mutes via #sound_button.
hook = """<script>
(function() {
  var userMuted = false;
  function ensureAudio(ev) {
    var btn = document.getElementById("sound_button");
    if (!btn) return;
    if (ev && ev.target && (ev.target === btn || btn.contains(ev.target))) {
      userMuted = (btn.getAttribute("data-icon") !== "volume_off");
      return;
    }
    if (userMuted) return;
    var login = document.getElementById("login-overlay");
    if (login && getComputedStyle(login).display !== "none") return;
    if (!document.querySelector("#screen canvas")) return;
    var audio = document.querySelector("audio");
    if (audio && audio.paused) {
      audio.play().catch(function() {});
    }
    if (btn.getAttribute("data-icon") === "volume_off") {
      btn.click();
    }
  }
  window.addEventListener("pointerdown", ensureAudio, {capture: true});
  window.addEventListener("keydown", ensureAudio, {capture: true});
})();
</script>
</body>"""

assert "</body>" in s, "</body> tag not found in index.html"
p.write_text(s.replace("</body>", hook, 1))
