# Copyright (c) 2026 Aldianokto
# Distributed under the Apache License, see the accompanying
# file LICENSE or https://www.apache.org/licenses/LICENSE-2.0.

# RPM spec that repackages the prebuilt release archives (it does not compile anything).
#
# Put these files in ~/rpmbuild/SOURCES and build:
#   xepay-linux-x64.tar.gz or xepay-linux-arm64.tar.gz   (from the GitHub release)
#   xepayd.service       (contrib/systemd/xepayd.service)
#   xepay.conf.example   (contrib/xepay.conf.example)
#   LICENSE
#   rpmbuild -bb packaging/rpm/xepay.spec
#
# The service is installed but not enabled, and /var/lib/xepay (wallet.dat) is never removed.
# Written without being run; test it on a throw-away machine first.

%global debug_package %{nil}
%global __strip /bin/true

Name:           xepay
Version:        0.2.0
Release:        1%{?dist}
Summary:        XEPAY CHAIN node, command line tool and miner
License:        Apache-2.0
URL:            https://github.com/xepay-project/xepay
%ifarch x86_64
Source0:        xepay-linux-x64.tar.gz
%endif
%ifarch aarch64
Source0:        xepay-linux-arm64.tar.gz
%endif
Source1:        xepayd.service
Source2:        xepay.conf.example
Source3:        LICENSE
ExclusiveArch:  x86_64 aarch64
BuildRequires:  systemd-rpm-macros
Requires(pre):  shadow-utils
%{?systemd_requires}

%description
XEPAY CHAIN (XEPC) is a Proof-of-Work blockchain with account-based state and
Ed25519 signatures. This package installs the node (xepayd), the command line
tool (xepay), the miner and the genesis tool, and a systemd service.

%prep
%setup -q -c

%build
# Nothing to build: the binaries come from the release archive.

%install
install -d %{buildroot}%{_bindir}
for bin in xepay xepayd xepay-miner xepay-genesis; do
    install -m 0755 $bin %{buildroot}%{_bindir}/$bin
done
install -d %{buildroot}%{_unitdir}
sed 's#/usr/local/bin/#%{_bindir}/#' %{SOURCE1} > %{buildroot}%{_unitdir}/xepayd.service
install -d %{buildroot}%{_docdir}/%{name}
install -m 0644 %{SOURCE2} %{buildroot}%{_docdir}/%{name}/xepay.conf.example
install -d %{buildroot}%{_localstatedir}/lib/xepay

%pre
getent group xepay >/dev/null || groupadd -r xepay
getent passwd xepay >/dev/null || useradd -r -g xepay -d %{_localstatedir}/lib/xepay -s /sbin/nologin -c "XEPAY CHAIN node" xepay
exit 0

%post
%systemd_post xepayd.service

%preun
%systemd_preun xepayd.service

%postun
%systemd_postun_with_restart xepayd.service

%files
%license %{SOURCE3}
%{_bindir}/xepay
%{_bindir}/xepayd
%{_bindir}/xepay-miner
%{_bindir}/xepay-genesis
%{_unitdir}/xepayd.service
%doc %{_docdir}/%{name}/xepay.conf.example
%dir %attr(0700,xepay,xepay) %{_localstatedir}/lib/xepay

%changelog
* Wed Dec 09 2026 Aldianokto <aldianokto@proton.me> - 0.2.0-1
- Package release 0.2.0

* Wed Dec 09 2026 Aldianokto <aldianokto@proton.me> - 0.1.1-1
- Package release 0.1.1
