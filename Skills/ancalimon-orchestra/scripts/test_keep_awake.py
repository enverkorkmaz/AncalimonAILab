import os
from pathlib import Path
import subprocess
import unittest


@unittest.skipUnless(os.name == "nt", "Windows only")
class KeepAwake(unittest.TestCase):
    def test_starts_in_windows_powershell(self):
        exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        script = Path(__file__).with_name("Invoke-KeepAwake.ps1")
        proc = subprocess.Popen([str(exe), "-NoProfile", "-NonInteractive", "-File", str(script),
                                 "-Minutes", "1"], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            line = proc.stdout.readline().decode("ascii", errors="replace")
            self.assertRegex(line, rf"^KEEPAWAKE_ON until=.+ minutes=1 pid={proc.pid}\s*$")
            self.assertIsNone(proc.poll())
        finally:
            proc.kill()
            proc.wait(timeout=10)
            proc.stdout.close()


if __name__ == "__main__":
    unittest.main()
