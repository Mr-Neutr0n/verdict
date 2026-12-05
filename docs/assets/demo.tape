# Charmbracelet VHS recording script for the Verdict 2-minute quickstart demo.
# Render with: vhs docs/assets/demo.tape
Output docs/assets/demo.gif

Require verdict

Set Shell "bash"
Set FontSize 16
Set Width 1000
Set Height 620
Set Padding 20
Set TypingSpeed 40ms

Type "verdict --help"
Enter
Sleep 2s

Type "cat examples/android_smoke.yaml"
Enter
Sleep 2.5s

Type "verdict run examples/android_smoke.yaml --output-dir verdict-report"
Enter
Sleep 4s
