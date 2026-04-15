<!-- Warning: Do not manually edit this file. See notes on gluon + helm-docs at the end of this file for more information. -->
# gateway-api

![Version: 1.5.1-bb.1](https://img.shields.io/badge/Version-1.5.1--bb.1-informational?style=flat-square) ![AppVersion: 1.5.1](https://img.shields.io/badge/AppVersion-1.5.1-informational?style=flat-square) ![Maintenance Track: bb_integrated](https://img.shields.io/badge/Maintenance_Track-bb_integrated-green?style=flat-square)

Helm chart for Gateway API CRDs

## Upstream References

- <https://github.com/kubernetes-sigs/gateway-api>

## Upstream Release Notes

- [Find upstream chart's release notes and CHANGELOG here](https://github.com/kubernetes-sigs/gateway-api/releases)

## Learn More

- [Application Overview](docs/overview.md)
- [Other Documentation](docs/)

## Pre-Requisites

- Kubernetes Cluster deployed
- Kubernetes config installed in `~/.kube/config`
- Helm installed

Install Helm

https://helm.sh/docs/intro/install/

## Deployment

- Clone down the repository
- cd into directory

```bash
helm install gateway-api chart/
```

## Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| unstableAPI.enabled | bool | `false` | Enables or disables the unstable API |

## Contributing

Please see the [contributing guide](./CONTRIBUTING.md) if you are interested in contributing.

---

_This file is programatically generated using `helm-docs` and some BigBang-specific templates. The `gluon` repository has [instructions for regenerating package READMEs](https://repo1.dso.mil/big-bang/product/packages/gluon/-/blob/master/docs/bb-package-readme.md)._

