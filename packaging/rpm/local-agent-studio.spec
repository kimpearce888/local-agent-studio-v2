Name:           local-agent-studio

# The engine libs ship inside the package (ENG-3); rpmbuild's automatic
# dependency generation must not treat them as external requirements.
%global __requires_exclude ^lib(llama|ggml|mtmd|tokenizer)

# No /usr/lib/.build-id links: the payload is exactly what the assembler
# staged, which is what rpm_install_check.py verifies file-for-file.
%global _build_id_links none
Version:        1.15.1
Release:        1%{?dist}
Summary:        Plans and builds software on your computer, piece by piece
License:        Apache-2.0
URL:            https://github.com/kimpearce888/local-agent-studio-v2
BuildArch:      x86_64
Source0:        local-agent-studio-%{version}.tar.gz

Requires:       python3 >= 3.10
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       gtksourceview5
Requires:       vte291-gtk4
Requires:       vulkan-loader
Requires:       git
Requires:       libsecret

%description
Local Agent Studio turns a plain request into a blueprint, builds the
pieces one at a time with a fresh helper each, writes the checks with a
different helper, assembles in layers, and reports honestly what was and
was not verified. Everything stays on your computer.

%prep
# The payload is pre-built by scripts/assemble_payload.py and shipped as
# Source0; nothing compiles - the app ships as pure Python and data.

%build
# Nothing to compile.

%install
mkdir -p %{buildroot}
tar -xzf %{SOURCE0} -C %{buildroot}

%files
%{_bindir}/local-agent-studio
/usr/lib/local-agent-studio/
%{_datadir}/applications/io.github.kimpearce888.local-agent-studio.desktop
%{_datadir}/metainfo/io.github.kimpearce888.local-agent-studio.metainfo.xml
%config(noreplace) /etc/apparmor.d/local-agent-studio-sandbox

%postun
# DST-6: uninstalling keeps the person's projects, models and settings,
# and the removal says where they live and how to delete them.
if [ "$1" = 0 ]; then
  echo "Local Agent Studio has been removed."
  echo "Kept, on purpose: your projects (the folder you chose), downloaded"
  echo "models and data (~/.local/share/local-agent-studio/), settings"
  echo "(~/.config/local-agent-studio/) and the cache (~/.cache/local-agent-studio/)."
  echo "Delete those folders to remove everything the app kept."
fi
