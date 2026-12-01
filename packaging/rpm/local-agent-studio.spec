Name:           local-agent-studio
Version:        1.10.0
Release:        1%{?dist}
Summary:        Plans and builds software on your computer, piece by piece
License:        Proprietary
URL:            https://github.com/kimpearce888/local-agent-studio-v2
BuildArch:      noarch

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
# The build script assembles the payload; the spec file verifies it.
echo "Packaging scaffolding - the release pipeline is a recorded next step."

%files
%{_bindir}/local-agent-studio
%{_datadir}/applications/io.github.kimpearce888.local-agent-studio.desktop
%{_datadir}/metainfo/io.github.kimpearce888.local-agent-studio.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/io.github.kimpearce888.local-agent-studio.svg
/usr/lib/local-agent-studio/
