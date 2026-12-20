# Steps provisioning leaves to you

In this order. "All hosts" unless a heading says otherwise. Where a file may hold
other settings already, look before you overwrite it.

## 1. Before provisioning

```
git clone https://git.hjarl.com/henrik/dotfiles.git ~/dotfiles
cd ~/dotfiles
sudo pacman -S --needed git yay uv
yay -S --needed git-secret
gpg --import <your private key>      # from your own backup
git secret reveal
```
Verify: `git secret list | xargs ls -l` shows each file.

mothership: steam needs `[multilib]` in /etc/pacman.conf (uncomment it
and its Include line, then `sudo pacman -Syu`).
Verify: `pacman -Si steam`.

## 2. linux-surface kernel and iptsd (sl3, spro5)

From the linux-surface wiki, Installation and Setup. Check that the fingerprint
shown is `87DE FA4A B94A 99A4 C8C3 1125 56C4 64BA AC42 1453` before signing.
```
curl -s https://raw.githubusercontent.com/linux-surface/linux-surface/master/pkg/keys/surface.asc | sudo pacman-key --add -
sudo pacman-key --finger 56C464BAAC421453
sudo pacman-key --lsign-key 56C464BAAC421453
grep -q '^\[linux-surface\]' /etc/pacman.conf || printf '\n[linux-surface]\nServer = https://pkg.surfacelinux.com/arch/\n' | sudo tee -a /etc/pacman.conf
sudo pacman -Syu
sudo pacman -S --needed linux-surface linux-surface-headers iptsd
sudo pacman -S --needed linux-firmware-marvell      # spro5 only: its WiFi
sudo reboot                                         # choose the surface kernel
```
Verify: `uname -r` contains `surface`; `systemctl list-units 'iptsd@*'` lists one.

## 3. Provisioning

```
cd ~/dotfiles
./provision/apply.py --dry-run | less
./provision/apply.py
```
It asks before it replaces or removes anything, and lists the leftovers of older
versions to choose from. Log out and in again when it has added you to a group.
To relink only, after a pull: `./provision/apply.py --only links`. `--only drift` lists
packages that `provision/hosts.toml` lacks.

The system step installs missing Neovim language tools through Mason. A new
Neovim install uses the plugin revisions in the linked `lazy-lock.json`.
On an existing install, back up a differing local lockfile before accepting
its replacement, then run `:Lazy restore` in Neovim to match the tracked revisions.

Run `./provision/apply.py --dry-run` again to check the remaining work. The Yazi
and Neovim setup commands can still be listed. On mothership, check that
`id -nG` includes `docker` and `libvirt`.

### Keyboard shortcuts and Realforce setup

F1–F10 select or create tmux windows. Shift+F1–F10 select Sway workspaces
across all applications. F11 returns to the last tmux window. F12 is the
tmux prefix. The Alt and Super shortcuts still work.

To send a function key to an application, press F12, then f, then the key.
For example, F12 f F2 opens Lazy in Neovim. F12 followed directly by
F1–F10 still moves the window.

On the Realforce, keyd can turn Caps Lock into Escape on tap and Alt on
hold, and the main Enter key into Enter on tap and Super on hold. This
applies system-wide, including outside Sway. The keypad Enter stays unchanged.

```sh
sudo pacman -S --needed keyd
sudo keyd monitor
```

Press a letter on the Realforce, note its device ID and exit with Ctrl+C.
Use the ID shown for that keypress. A USB switch may report the same ID
for every keyboard connected through it. Check for an existing configuration
for that device before installing.

```sh
cd ~/dotfiles
(
    printf 'Realforce device ID: '
    read -r keyboard_id || exit 1
    printf '%s\n' "$keyboard_id" | grep -Eq '^[[:xdigit:]]{4}:[[:xdigit:]]{4}(:[[:xdigit:]]+)?$' || exit 1
    tmp=$(mktemp -d) || exit 1
    trap 'rm -f "$tmp/realforce.conf"; rmdir "$tmp"' EXIT
    sed "s/@DEVICE_ID@/$keyboard_id/" scripts/realforce.conf.in > "$tmp/realforce.conf" &&
        keyd check "$tmp/realforce.conf" &&
        sudo install -Dm644 "$tmp/realforce.conf" /etc/keyd/realforce.conf &&
        sudo systemctl enable --now keyd &&
        sudo keyd reload
)
```

Test both taps, then hold Caps Lock and press h in tmux. Hold Enter for
200 ms and press 1 to select workspace 1. If typing feels wrong, stop the
service with `sudo systemctl stop keyd`. To undo just this mapping, run
`sudo mv /etc/keyd/realforce.conf /etc/keyd/realforce.conf.disabled`
and `sudo systemctl restart keyd`.

## 4. SSH unlock (mothership, droneship)

Provisioning sets it up; this checks it, and offers repairs one by one. It reads files
with sudo. Nothing is copied to dracut before a key may unlock, and the initramfs
is only rebuilt if you say yes.
```
./provision/apply.py --only unlock
```
If it finds no public key to offer, add one (a key of its own is best):
```
sudo install -d -m 755 /etc/dracut-crypt-ssh
sudo install -m 600 /dev/null /etc/dracut-crypt-ssh/authorized_keys   # only if there is none
sudoedit /etc/dracut-crypt-ssh/authorized_keys
```
Note the host key: `ssh-keygen -lf /etc/dracut-crypt-ssh/ssh_host_ed25519_key.pub`.
For the first test, keep the console accessible and run `sudo reboot`. At the disk
passphrase prompt, connect from another machine with `ssh -p 222 root@<host>` and
verify the host key. In the boot shell, run

```bash
( IFS= read -rs -p 'Disk passphrase: ' pass && printf '%s' "$pass" | unlock )
```

Type the LUKS passphrase at the prompt and press Enter. Bash hides the input and
the pipe closes after sending it. Some builds of `unlock` print a memory-lock
warning and continue. The boot SSH connection closes as the system starts.

## 5. Accounts

Calendars and contacts (Google, see the vdirsyncer documentation):
```
vdirsyncer discover
vdirsyncer sync
```
Verify: `systemctl --user list-timers vdirsyncer.timer`; `khal list`; `khard list`.

Firefox: in about:config, set `full-screen-api.ignore-widgets` to `true`.
Verify: a video's fullscreen stays within its window.

Gitea, for `gt` and `tea-dash` (the token goes in the keyring):
```
gt auth login --host git.hjarl.com
```
Verify: `gt auth status --verify`; `tea-dash` shows your pull requests.

### Thunderbird on mothership

Export local address books and any local calendars from the existing profile.
Keep that profile available for local mail, contacts, and other data while you
check the new one. Quit Thunderbird, run `thunderbird -P`, and use
**Create Profile** to make a profile named `dotfiles-clean` in a new directory.
Note the directory shown by the wizard and close the profile manager.

```sh
profile="$HOME/.thunderbird/REPLACE-WITH-NEW-PROFILE-DIRECTORY"
ln -sT -- "$HOME/dotfiles/custom-mothership/thunderbird/user.js" "$profile/user.js" &&
    thunderbird -P dotfiles-clean
```

Try Gmail in the clean profile before importing anything. Select **OAuth2**
on both `imap.gmail.com:993` and `smtp.gmail.com:465`, with **SSL/TLS** and
the full Gmail address as the username. Complete sign-in in the Google
window. [Gmail setup documentation](https://support.google.com/mail/answer/7126229)

Re-add the existing IMAP account, network calendars and CardDAV address
books, then import the local exports. Install the Norwegian Bokmål dictionary
as the only add-on to leave out tbkeys-lite.
[Thunderbird dictionaries](https://services.addons.thunderbird.net/nb-no/thunderbird/language-tools/)

In the Inbox column picker, select Attachment, Starred, Subject,
Correspondents and Date. Use **Apply columns to** if you want the same columns
in other folders. Check mail, calendars and contacts before making
`dotfiles-clean` the default from Profile Manager (`thunderbird -P`).

## 6. Out of memory: kill the user's programs first

`OOMScoreAdjust` only works in services (systemd ignores it in `user.slice`, where
this step used to put it).
```
sudo install -d /etc/systemd/system/user@.service.d
printf '[Service]\nOOMScoreAdjust=500\n' | sudo tee /etc/systemd/system/user@.service.d/oom.conf
sudo systemctl daemon-reload
```
Verify, after the next login: `systemctl show -p OOMScoreAdjust user@$(id -u)`.

## 7. Beep

```
echo 'blacklist pcspkr' | sudo tee /etc/modprobe.d/nobeep.conf
sudo modprobe -r pcspkr
```
Verify: `lsmod | grep pcspkr` shows nothing.

## 8. Firewall

Allow ssh before enabling it. The k8s hosts also need forwarding and port 2222.
```
sudo ufw allow 22/tcp comment ssh
sudo ufw allow 2222              # mothership, droneship
sudo ufw default allow routed    # mothership, droneship
sudo ufw enable
sudo systemctl enable --now ufw
```
Verify: `sudo ufw status verbose`.

## 9. k8s (mothership, droneship)

- `sudoedit /etc/hosts`: one line per node. Verify: `getent hosts <node>`.
- in the hjarl-system checkout:
  ```
  uv run -m hosts plan <node>
  uv run -m hosts apply <node>
  ```
  Verify: `kubectl get nodes`.
- coolercontrol's log level (provisioning copies it):
  `sudo systemctl restart coolercontrold`.
  Verify: `systemctl show -p Environment coolercontrold` has `CC_LOG=WARN`.

## 10. Home Assistant and Music Assistant (mothership)

```
~/dotfiles/scripts/run_homeassistant.sh
~/dotfiles/scripts/run_musicassistant.sh
```
Verify: `docker ps` lists both (they restart by themselves from then on).
Home Assistant's configuration lives only in `~/.config/homeassistant` on mothership, not in the dotfiles; back it up with the rest of mothership.

## 11. Virtual machines (mothership)

```
sudo sed -i.bak 's/^#\?firewall_backend = .*/firewall_backend = "iptables"/' /etc/libvirt/network.conf
sudo systemctl restart libvirtd
```
Verify: `grep ^firewall_backend /etc/libvirt/network.conf`;
`virsh -c qemu:///system net-list` shows `default` active.

For Windows, download its ISO and the virtio driver ISO. In virt-manager:
- CPUs: uncheck "Copy host CPU configuration", select host-passthrough
- Disk: set "Disk bus" to VirtIO
- NIC: set "Device model" to virtio
- Add Hardware > Storage > CDROM: the virtio driver ISO
