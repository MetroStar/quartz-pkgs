# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---
## [0.40.0-bb.1] (2026-04-09)

### Fixed
- Fixed YAML document separator being concatenated with previous line when multiple ClusterRoles are defined
- Fixed `apiGroups` to `apiGroup` (singular) in ClusterRoleBinding subjects for Group/User kinds

---
## [0.40.0-bb.0] (2026-01-01)

### Updated
- Updated headlamp dependency chart 0.39.0 -> 0.40.0
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) v0.39.0 -> v0.40.0
- Updated registry1.dso.mil/ironbank/opensource/kubernetes/kubectl (source) v1.33.6 -> v1.34.6
- Updated cypress (source) 15.8.1 -> 15.10.0
- Updated bb-common 0.12.0 -> 0.14.0
- Updated gluon 0.9.7 -> 0.9.8

## [0.39.0-bb.2] (2025-01-20)

### Changed
- Added SSO Integration with Keycloak and Group Mapping to CustomRoleBindings

## [0.39.0-bb.1] (2025-12-30)

### Changed
- Migrated to bb-common istio and network policy implementation

## [0.39.0-bb.0] (2025-12-23)

### Updated
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) v0.38.0 -> v0.39.0
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) 0.38.0 -> 0.39.0
- Updated headlamp dependency chart 0.38.0 -> 0.39.0
- Updated gluon dependency chart 0.9.6 -> 0.9.7
- Updated cypress test
- Updated cypress (source) 15.7.0 -> 15.8.1

## [0.38.0-bb.0] (2025-11-24)

### Updated

- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) v0.37.0 -> v0.38.0
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) 0.37.0 -> 0.38.0
- Updated registry1.dso.mil/ironbank/opensource/kubernetes/kubectl (source) v1.33.5 -> v1.33.6
- Updated cypress (source) 15.6.0 -> 15.7.0

## [0.37.0-bb.1] (2025-11-11)

### Removed
- Removed subchart deps/prometheus-blackbox-exporter from headlamp

## [0.37.0-bb.0] (2025-11-07)

### Updated
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) v0.36.0 -> v0.37.0
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) 0.36.0 -> 0.37.0
- Updated cypress (source) 15.5.0 -> 15.6.0

## [0.36.0-bb.5] (2025-10-30)

### Updated
- Updated gluon 0.9.5 -> 0.9.6

## [0.36.0-bb.4] (2025-10-20)

### Updated
- Updated cypress (source) 15.4.0 -> 15.5.0

## [0.36.0-bb.3] (2025-10-16)

### Updated
- Updated gluon 0.9.3 -> 0.9.5
- Updated ironbank/opensource/prometheus-operator/prometheus-config-reloader v0.85.0 -> v0.86.1

## [0.36.0-bb.2] (2025-10-16)

### Updated
- Updated the egress-api network policy template to allow setting vpcCidr

## [0.36.0-bb.1] (2025-10-14)

### Updated
- Remove waitJob image reference  

## [0.36.0-bb.0] (2025-10-09)

### Updated
- Updated cypress (source) 15.0.0 -> 15.4.0
- Updated headlamp image tag to 0.36.0
- Updated gluon 0.9.2 -> 0.9.3
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp to v0.36.0

## [0.35.0-bb.2] (2025-09-26)

### Updated

- Created a new pre-defined clusterrolebinding.yaml to include limited dev access
- Created a .md file in the doc to summarize operations

## [0.35.0-bb.1] (2025-09-25)

### Updated

- Updated gluon 0.9.0 -> 0.9.1
- Updated cypress (source) 15.0.0 -> 15.3.0

## [0.35.0-bb.0] (2025-09-15)

### Added

- Updated chart to 0.35.0
- gluon 0.8.4 -> 0.9.0
- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp 0.34.0 -> 0.35.0
- registry1.dso.mil/ironbank/opensource/kubernetes/kubectl (source) v1.33.4 -> v1.33.5
- cypress (source) ^14.3.0 -> ^15.0.0

## [0.34.0-bb.3] (2025-09-03)

### Added

- Added config-reloader image to chart

## [0.34.0-bb.2] (2025-08-27)

### Changed

- Updated gluon 0.7.0 -> 0.8.4
- Updated ironbank/opensource/prometheus-operator/prometheus-config-reloader v0.84.0 -> v0.85.0
- Updated ironbank/opensource/kubernetes/kubectl (source) v1.32.7 -> v1.33.4

## [0.34.0-bb.1] (2025-08-06)

### Updated

- Converted chart to passthrough pattern

## [0.34.0-bb.0] (2025-08-04)

### Updated

- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) v0.33.0 -> v0.34.0

## [0.33.0-bb.0] (2025-08-01)

### Updated

- gluon `0.6.3` -> `0.7.0`
- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp (source) `v0.32.0` -> `v0.33.0`
- Updated cypress `14.5.2` -> `14.5.3`

## [0.32.1-bb.3] (2025-07-29)

### Added

- Flux plugin cypress test

## [0.32.1-bb.2] (2025-07-18)

### Updated

- Updated registry1.dso.mil//ironbank/opensource/prometheus-operator/prometheus-config-reloader `v0.83.0` -> `v0.84.0`
- Updated registry1.dso.mil/ironbank/opensource/kubernetes/kubectl `v1.32.6` -> `v1.32.7`
- Updated cypress `14.5.1` -> `14.5.2`

## [0.32.1-bb.1] (2025-07-17)

### Updated

- Updated istio virtual service config to support baseURL configuration

## [0.32.1-bb.0] (2025-07-07)

### Updated

- Updated headlamp `0.31.1` -> `0.32.1`
- Updated gluon `0.6.2` -> `0.6.3`
- Updated ironbank/opensource/prometheus/blackbox_exporter `v0.26.0` -> `v0.27.0`
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp `v0.31.1` -> `v0.32.0`
- Updated registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp `0.31.1` -> `0.32.0`
- Updated registry1.dso.mil/ironbank/opensource/prometheus/blackbox_exporter`v0.26.0` -> `v0.27.0`
- Updated cypress `14.5.0` -> `14.5.1`

## [0.31.1-bb.1] (2025-06-23)

### Updated

- registry1.dso.mil/ironbank/opensource/kubernetes/kubectl v1.32.5 -> v1.32.6
- Updated cypress 14.4.1 -> 14.5.0

## [0.31.1-bb.0] (2025-06-11)

### Updated

- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp v0.31.0 -> v0.31.1
- Updated cypress 14.4.0 -> 14.4.1

## [0.31.0-bb.0] (2025-05-30)

### Changed

- gluon 0.5.21 -> 0.6.2
- cypress 14.3.2 -> 14.4.0
- registry1.dso.mil//ironbank/opensource/prometheus-operator/prometheus-config-reloader v0.82.1 -> v0.83.0
- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp v0.30.0 -> v0.31.0
- registry1.dso.mil/ironbank/opensource/kubernetes/kubectl v1.32.4 -> v1.32.5

## [0.30.1-bb.8] (2025-05-29)

### Added

- Istio Operator-less network policy support

## [0.30.1-bb.7] (2025-05-09)

### Changed

- Updated gluon 0.5.17 -> 0.5.21
- Updated prometheus-blackbox-exporter chart 9.4.0 -> 9.5.0

## [0.30.1-bb.6] (2025-05-06)

### Changed

- Updated gluon 0.5.16 -> 0.5.17

## [0.30.1-bb.5] (2025-04-29)

### Changed

- Updated gluon 0.5.15 -> 0.5.16
- Updated registry1.dso.mil/ironbank/opensource/prometheus-operator/prometheus-config-reloader v0.81.0 -> v0.82.0
- Updated registry1.dso.mil/ironbank/opensource/kubernetes/kubectl (source) v1.32.3 -> v1.32.4
- cypress (source) dependencies minor 14.3.0 -> 14.3.2

## [0.30.1-bb.4] (2025-04-28)

### Changed

- Fixed kiali auth policy filename

## [0.30.1-bb.3] (2025-04-23)

### Changed

- Integrated with service monitoring
- Added prometheus-blackbox-exporter subchart dependency

## [0.30.1-bb.2] (2025-04-15)

### Changed

- registry1.dso.mil/ironbank/opensource/kubernetes/kubectl v1.30.11 -> v1.32.3
- Added cypress 14.2.0 -> 14.3.0

## [0.30.1-bb.1] (2025-04-01)

### Changed

- Integrated with Keycloak SSO

## [0.30.1-bb.0] (2025-03-29)

### Changed

- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp v0.29.0 -> v0.30.0
- Added cypress (source) 14.2.0 -> 14.2.1

## [0.29.0-bb.3] (2025-03-25)

### Changed

- Added registry1.dso.mil/ironbank/opensource/kubernetes/kubectl v1.30.10 -> v1.30.11

## [0.29.0-bb.2] - 2025-03-24

### Changed

- cypress dependencies minor 14.1.0 -> 14.2.0

## [0.29.0-bb.1] - 2025-03-13

### Changed

- Added test-wait-job
- Added wait script
- Added waitjob

## [0.29.0-bb.0] - 2025-03-01

### Changed

- registry1.dso.mil/ironbank/opensource/headlamp-k8s/headlamp v0.28.0 -> v0.29.0

## [0.28.0-bb.3] - 2025-02-26

### Added

- Added renovate configuration

## [0.28.0-bb.2] - 2025-02-25

### Added

- Added cypress test

## [0.28.0-bb.1] - 2025-02-21

### Added

- Fixed virtual service
- Added network policy: egress-kube-api.yaml

## [0.28.0-bb.0] - 2025-02-10

### Added

- Added kptfile
- Added upstream files
- appVersion 0.28.0

## [0.26.0-bb.0] - 2024-11-19

### Added

- Initial chart version 0.26.0-bb.0
- appVersion 0.26.0
