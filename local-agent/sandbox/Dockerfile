FROM python:3.12-bookworm

ARG GH_VERSION=2.108.0
ARG GH_AMD64_SHA256=09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e
ARG GH_ARM64_SHA256=46bb1b078dc84ce817b6a14dc1eeb3e1d7c7e6c16f61a84b73ed8a2f4466df02

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git gzip tar util-linux \
 && rm -rf /var/lib/apt/lists/* \
 && arch="$(dpkg --print-architecture)" \
 && case "$arch" in \
      amd64) gh_arch="amd64"; expected="$GH_AMD64_SHA256" ;; \
      arm64) gh_arch="arm64"; expected="$GH_ARM64_SHA256" ;; \
      *) echo "Unsupported architecture: $arch" >&2; exit 1 ;; \
    esac \
 && curl -fsSL "https://github.com/cli/cli/releases/download/v${GH_VERSION}/gh_${GH_VERSION}_linux_${gh_arch}.tar.gz" -o /tmp/gh.tar.gz \
 && echo "${expected}  /tmp/gh.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/gh.tar.gz -C /tmp \
 && install -m 0755 "/tmp/gh_${GH_VERSION}_linux_${gh_arch}/bin/gh" /usr/local/bin/gh \
 && rm -rf /tmp/gh.tar.gz "/tmp/gh_${GH_VERSION}_linux_${gh_arch}" \
 && git --version \
 && gh --version
