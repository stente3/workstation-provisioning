# Post-installation guide

This guide complements the provisioning tool. It covers the steps that remain
manual after `workstation-provisioning install`.

The tool does **not** remove packages or delete existing configurations. Any
existing configuration file replaced during deployment is backed up with a
`.bak-YYYYMMDD-HHMMSS` suffix.

## 1. Run the provisioning tool

From the `workstation-provisioning/` directory:

```bash
PYTHONPATH=src python3 -m workstation_provisioning install --dry-run
PYTHONPATH=src python3 -m workstation_provisioning install
```

You can also install the entry point and use it directly:

```bash
python3 -m pip install --user -e .
workstation-provisioning install
```

Do not run it with `sudo`. It requests privileges only for `pacman`. It requires
Archcraft and an internet connection. If `yay` or `paru` is not installed and
`packages/aur.txt` is not empty, the packages step fails before installing
anything.

The packages step installs the official repositories in one `pacman`
transaction, followed by the AUR packages in one helper command. It does not
perform a full system upgrade.

## 2. Restart the graphical session

To activate the KDE file chooser portal, log out and back in. The configuration
is written to `~/.config/xdg-desktop-portal/portals.conf`. You can also try:

```bash
systemctl --user restart xdg-desktop-portal.service
```

Restart open applications before testing the file chooser again.

## 3. Finish LazyVim setup

The deploy step symlinks `config/nvim` to `~/.config/nvim`. Open Neovim and let
it download plugins:

```bash
nvim
```

If `~/.config/nvim` already existed, it was moved to
`~/.config/nvim.bak-<timestamp>`.

## 4. Configure Node.js and Rust

The package step installs `nvm` and `rustup`. To use `nvm` in new shells, add to
your shell startup file (for example `~/.bashrc`):

```bash
source /usr/share/nvm/init-nvm.sh
```

Then install the Node.js LTS and set it as default:

```bash
nvm install --lts
nvm alias default 'lts/*'
nvm use node
node --version
npm --version
```

`rustup` installs the toolchain manager. To install Rust:

```bash
rustup default stable
```

## 5. Configure Brave manually

Enable dark mode from Brave settings. Install only the extensions you actually
need and review their permissions and reputation first.

Brave is installed as `brave-bin` from the AUR. Do not also run the upstream
`curl | sh` installer.

## 6. If no AUR helper is installed

The packages step fails if AUR packages are declared and no helper is available.
Install `yay` or `paru`, then run:

```bash
workstation-provisioning packages
```

## 7. Recovering from signature or keyring errors

Use these commands only if `pacman` reports signature issues or an outdated
keyring:

```bash
sudo pacman -Sy --needed archlinux-keyring
sudo pacman-key --init
sudo pacman-key --populate archlinux
sudo pacman -Syu
```

Do not use `pacman -Sy` alone to install regular packages; it can cause a
partial upgrade.

## 8. Backups and verification

Backups use a `.bak-YYYYMMDD-HHMMSS` suffix next to the original file or
directory. Review them before deleting anything.

Check the installed components:

```bash
flameshot --version
nvim --version
zathura --version
node --version
```

Inspect the provisioning state at any time:

```bash
workstation-provisioning doctor
```

Also test the file chooser from Brave and Obsidian, and take a screenshot with
Flameshot.
