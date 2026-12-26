# Used by COPR ("make srpm"), see packaging/fedora/README.md. Runs as root in a Fedora which is thrown away afterwards
srpm:
	dnf -y install git-core rpm-build curl
	./packaging/fedora/srpm.sh "$(outdir)"
