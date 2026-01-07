import sys
import os
import paramiko
import time
import re


REMOTE_USER = "kniti"
REMOTE_PASS = "Charlemagne@1"
REMOTE_PORT = 22

OVERLAY_CONF = "/etc/overlayroot.conf"
ENABLE_LINE = 'overlayroot="tmpfs"'
DISABLE_LINE = 'overlayroot="disabled"'


def get_overlay_status(file_content: str) -> str:
     """
     Returns 'enabled' if overlayroot="tmpfs" is active (even if commented).
     Returns 'disabled' if overlayroot="disabled" is present (even if commented).
     """
     for line in file_content.splitlines():
          if 'overlayroot=' in line:
               line_clean = line.strip().lstrip("#").strip()
               if line_clean == ENABLE_LINE:
                    return "enabled"
               elif line_clean == DISABLE_LINE:
                    return "disabled"
     return "unknown"


def read_remote_overlay_conf(client) -> str:
     stdin, stdout, stderr = client.exec_command(f"cat {OVERLAY_CONF}")
     return stdout.read().decode()


def read_local_overlay_conf() -> str:
     with open(OVERLAY_CONF, "r") as file:
          return file.read()


def update_local_overlay_conf(new_line: str):
     with open(OVERLAY_CONF, "r") as file:
          lines = file.readlines()

     found = False
     for i, line in enumerate(lines):
          if "overlayroot=" in line:
               lines[i] = f"{new_line}\n"
               found = True
               break

     if not found:
          lines.append(f"{new_line}\n")

     with open(OVERLAY_CONF, "w") as file:
          file.writelines(lines)

     os.system("update-initramfs -u")
     time.sleep(1)
     os.system("reboot")


def update_remote_overlay_conf(client, new_line: str):
     escaped_line = new_line.replace('"', '\\"')
     command = f"""
     echo '{REMOTE_PASS}' | sudo -S bash -c '
     if grep -q "overlayroot=" {OVERLAY_CONF}; then
     sed -i "s/^#*overlayroot=.*/{escaped_line}/" {OVERLAY_CONF}
     else
     echo "{escaped_line}" >> {OVERLAY_CONF}
     fi
     update-initramfs -u
     sleep 2
     reboot
     '
     """
     stdin, stdout, stderr = client.exec_command(command)
     return stdout.read().decode(), stderr.read().decode()


def toggle_overlay_local():
     content = read_local_overlay_conf()
     status = get_overlay_status(content)
     print(f"🖥️ Local overlayroot is currently: {status}")

     if status == "enabled":
          print("🔻 Disabling overlayroot locally...")
          os.system("overlayroot-chroot")  # required for write access
          update_local_overlay_conf(DISABLE_LINE)
     elif status == "disabled":
          print("🔺 Enabling overlayroot locally...")
          update_local_overlay_conf(ENABLE_LINE)
     else:
          print("❓ Unknown local status")


def toggle_overlay_remote(host):
     try:
          print(f"🌐 Connecting to {host} ...")
          client = paramiko.SSHClient()
          client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
          client.connect(host, REMOTE_PORT, REMOTE_USER, REMOTE_PASS)

          content = read_remote_overlay_conf(client)
          status = get_overlay_status(content)
          print(f"🌐 Remote overlayroot on {host} is: {status}")

          if status == "enabled":
               print("🔻 Disabling overlayroot remotely...")
               new_line = DISABLE_LINE
          elif status == "disabled":
               print("🔺 Enabling overlayroot remotely...")
               new_line = ENABLE_LINE
          else:
               print("❓ Unknown remote status")
               client.close()
               return

          stdout, stderr = update_remote_overlay_conf(client, new_line)
          print("✅ Remote command output:")
          print(stdout)
          if stderr.strip():
               print("⚠️ Remote command error:")
               print(stderr)

          client.close()

     except Exception as e:
          print(f"❌ Failed to toggle overlayroot on {host}: {str(e)}")


if __name__ == "__main__":

     if len(sys.argv) == 1:
          # Run for local system
          toggle_overlay_local()
     elif len(sys.argv) == 2:
          # Run for remote system with IP
          remote_ip = sys.argv[1]
          toggle_overlay_remote(remote_ip)
     else:
          print("Usage:")
          print("  python3 overlayroot.py               # for local toggle")
          print("  python3 overlayroot.py <remote_ip>  # for remote toggle")
