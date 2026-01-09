#! /usr/bin/env sh
set -euxo pipefail

go test -tags=netgo ./model -ginkgo.skip='IsAudioFile' -v
