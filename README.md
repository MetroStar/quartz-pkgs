<!-- Warning: Do not manually edit this file. See notes on gluon + helm-docs at the end of this file for more information. -->
# kyverno

![Version: 3.8.1-bb.2](https://img.shields.io/badge/Version-3.8.1--bb.2-informational?style=flat-square) ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square) ![AppVersion: v1.18.1](https://img.shields.io/badge/AppVersion-v1.18.1-informational?style=flat-square) ![Maintenance Track: bb_integrated](https://img.shields.io/badge/Maintenance_Track-bb_integrated-green?style=flat-square)

Kubernetes Native Policy Management

## Upstream References

- <https://kyverno.io/>
- <https://github.com/kyverno/kyverno>

## Upstream Release Notes

- [Find our upstream chart's CHANGELOG here](https://github.com/kyverno/kyverno/blob/main/CHANGELOG.md)
- [and our upstream application release notes here](https://github.com/kyverno/kyverno/releases)

## Learn More

- [Application Overview](docs/overview.md)
- [Other Documentation](docs/)

## Pre-Requisites

- Kubernetes Cluster deployed
- Kubernetes config installed in `~/.kube/config`
- Helm installed

Kubernetes: `>=1.25.0-0`

Install Helm

https://helm.sh/docs/intro/install/

## Deployment

- Clone down the repository
- cd into directory

```bash
helm install kyverno chart/
```

## Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| networkPolicies.enabled | bool | `false` |  |
| networkPolicies.ingress.defaults.allowPrometheusToIstioSidecar.enabled | bool | `false` |  |
| networkPolicies.ingress.definitions.kubeAPI.from[0].ipBlock.cidr | string | `"192.168.0.0/16"` |  |
| networkPolicies.ingress.definitions.kubeAPI.from[1].ipBlock.cidr | string | `"172.16.0.0/12"` |  |
| networkPolicies.ingress.definitions.kubeAPI.from[2].ipBlock.cidr | string | `"10.0.0.0/8"` |  |
| networkPolicies.ingress.to.kyverno-admission-controller:9443.podSelector.matchLabels."app.kubernetes.io/component" | string | `"admission-controller"` |  |
| networkPolicies.ingress.to.kyverno-admission-controller:9443.from.definition.kubeAPI | bool | `true` |  |
| networkPolicies.ingress.to.kyverno:8000.podSelector.matchLabels."app.kubernetes.io/instance" | string | `"kyverno-kyverno"` |  |
| networkPolicies.ingress.to.kyverno:8000.from.k8s.monitoring/prometheus | bool | `true` |  |
| networkPolicies.egress.defaults.allowIstiod.enabled | bool | `false` |  |
| networkPolicies.egress.definitions.private-registry.to[0].ipBlock.cidr | string | `"15.205.173.153/32"` |  |
| networkPolicies.egress.definitions.private-registry.ports[0].port | int | `443` |  |
| networkPolicies.egress.definitions.private-registry.ports[0].protocol | string | `"TCP"` |  |
| networkPolicies.egress.from.kyverno-admission-controller.podSelector.matchLabels."app.kubernetes.io/component" | string | `"admission-controller"` |  |
| networkPolicies.egress.from.kyverno-admission-controller.to.definition.private-registry | bool | `true` |  |
| networkPolicies.egress.from.kyverno-admission-controller.to.definition.kubeAPI | bool | `true` |  |
| networkPolicies.egress.from.kyverno-migrate-resources.podSelector.matchLabels."batch.kubernetes.io/job-name" | string | `"kyverno-kyverno-migrate-resources"` |  |
| networkPolicies.egress.from.kyverno-migrate-resources.to.definition.kubeAPI | bool | `true` |  |
| networkPolicies.externalRegistries | object | `{"allowEgress":false,"ports":[]}` | This section will be deprecated in the next major release in favor of the bb-common definition |
| networkPolicies.additionalPolicies | list | `[]` |  |
| istio.enabled | bool | `false` |  |
| openshift | bool | `false` |  |
| bbtests.enabled | bool | `false` |  |
| bbtests.scripts.image | string | `"registry1.dso.mil/ironbank/opensource/kubernetes/kubectl:v1.35.5"` |  |
| bbtests.scripts.additionalVolumeMounts[0].name | string | `"kyverno-bbtest-manifest"` |  |
| bbtests.scripts.additionalVolumeMounts[0].mountPath | string | `"/yaml"` |  |
| bbtests.scripts.additionalVolumes[0].name | string | `"kyverno-bbtest-manifest"` |  |
| bbtests.scripts.additionalVolumes[0].configMap.name | string | `"kyverno-bbtest-manifest"` |  |
| global.image.registry | string | `"registry1.dso.mil"` | Global value that allows to set a single image registry across all deployments. When set, it will override any values set under `.image.registry` across the chart. |
| global.image.pullPolicy | string | `"IfNotPresent"` |  |
| global.imagePullSecrets[0].name | string | `"private-registry"` |  |
| global.resyncPeriod | string | `"15m"` |  |
| global.templating.enabled | bool | `false` |  |
| global.templating.debug | bool | `false` |  |
| global.templating.version | string | `nil` |  |
| upstream.nameOverride | string | `"kyverno"` |  |
| upstream.fullnameOverride | string | `"kyverno"` |  |
| upstream.namespaceOverride | string | `nil` |  |
| upstream.upgrade.fromV2 | bool | `true` | Upgrading from v2 to v3 is not allowed by default, set this to true once changes have been reviewed. |
| upstream.apiVersionOverride.podDisruptionBudget | string | `"policy/v1"` | Override api version used to create `PodDisruptionBudget` resources. When not specified the chart will check if `policy/v1/PodDisruptionBudget` is available to determine the api version automatically. |
| upstream.crds.install | bool | `true` |  |
| upstream.crds.migration.enabled | bool | `true` |  |
| upstream.crds.migration.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.crds.migration.image.repository | string | `"ironbank/opensource/kyverno/kyvernocli"` |  |
| upstream.crds.migration.image.tag | string | `"v1.18.1"` |  |
| upstream.crds.migration.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.config.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.existingImagePullSecrets | list | `["private-registry"]` | Existing Image pull secrets for image verification policies, this will define the `--imagePullSecrets` argument |
| upstream.webhooksCleanup.enabled | bool | `true` | Create a helm pre-delete hook to cleanup webhooks. |
| upstream.webhooksCleanup.image.registry | string | `"registry1.dso.mil"` |  |
| upstream.webhooksCleanup.image.repository | string | `"ironbank/opensource/kubernetes/kubectl"` |  |
| upstream.webhooksCleanup.image.tag | string | `"v1.35.5"` |  |
| upstream.webhooksCleanup.image.pullPolicy | string | `nil` |  |
| upstream.webhooksCleanup.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.webhooksCleanup.podSecurityContext.runAsUser | int | `1001` |  |
| upstream.webhooksCleanup.podSecurityContext.runAsGroup | int | `1001` |  |
| upstream.webhooksCleanup.podSecurityContext.runAsNonRoot | bool | `true` |  |
| upstream.webhooksCleanup.securityContext.runAsUser | int | `1001` |  |
| upstream.webhooksCleanup.securityContext.runAsGroup | int | `1001` |  |
| upstream.webhooksCleanup.securityContext.runAsNonRoot | bool | `true` |  |
| upstream.webhooksCleanup.securityContext.privileged | bool | `false` |  |
| upstream.webhooksCleanup.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| upstream.webhooksCleanup.securityContext.readOnlyRootFilesystem | bool | `true` |  |
| upstream.webhooksCleanup.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| upstream.webhooksCleanup.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| upstream.webhooksCleanup.resources.limits.cpu | string | `"0.5"` |  |
| upstream.webhooksCleanup.resources.limits.memory | string | `"256Mi"` |  |
| upstream.webhooksCleanup.resources.requests.cpu | string | `"0.5"` |  |
| upstream.webhooksCleanup.resources.requests.memory | string | `"256Mi"` |  |
| upstream.grafana.enabled | bool | `false` |  |
| upstream.features.policyExceptions.enabled | bool | `true` |  |
| upstream.features.policyExceptions.namespace | string | `"kyverno"` |  |
| upstream.admissionController.rbac.serviceAccount.automountServiceAccountToken | bool | `true` |  |
| upstream.admissionController.rbac.coreClusterRole.extraResources[0].apiGroups[0] | string | `"*"` |  |
| upstream.admissionController.rbac.coreClusterRole.extraResources[0].resources[0] | string | `"*"` |  |
| upstream.admissionController.rbac.coreClusterRole.extraResources[0].verbs[0] | string | `"get"` |  |
| upstream.admissionController.rbac.coreClusterRole.extraResources[0].verbs[1] | string | `"list"` |  |
| upstream.admissionController.rbac.coreClusterRole.extraResources[0].verbs[2] | string | `"watch"` |  |
| upstream.admissionController.rbac.clusterRole.extraResources | list | `[{"apiGroups":["*"],"resources":["*"],"verbs":["get","list","watch"]}]` | Extra resource permissions to add in the cluster role |
| upstream.admissionController.createSelfSignedCert | bool | `false` | Create self-signed certificates at deployment time. The certificates won't be automatically renewed if this is set to `true`. |
| upstream.admissionController.replicas | int | `3` | Desired number of pods |
| upstream.admissionController.podSecurityContext.runAsUser | int | `10001` |  |
| upstream.admissionController.podSecurityContext.runAsGroup | int | `10001` |  |
| upstream.admissionController.podSecurityContext.runAsNonRoot | bool | `true` |  |
| upstream.admissionController.podDisruptionBudget.enabled | bool | `false` |  |
| upstream.admissionController.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.admissionController.initContainer.image.registry | string | `nil` |  |
| upstream.admissionController.initContainer.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.admissionController.initContainer.image.repository | string | `"ironbank/opensource/kyverno/kyvernopre"` |  |
| upstream.admissionController.initContainer.image.tag | string | `"v1.18.1"` |  |
| upstream.admissionController.initContainer.image.pullPolicy | string | `nil` |  |
| upstream.admissionController.initContainer.resources.limits | object | `{"cpu":1,"memory":"1Gi"}` | Pod resource limits |
| upstream.admissionController.initContainer.resources.requests | object | `{"cpu":"10m","memory":"64Mi"}` | Pod resource requests |
| upstream.admissionController.initContainer.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"privileged":false,"readOnlyRootFilesystem":true,"runAsGroup":10001,"runAsNonRoot":true,"runAsUser":10001,"seccompProfile":{"type":"RuntimeDefault"}}` | Container security context |
| upstream.admissionController.container.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.admissionController.container.image.repository | string | `"ironbank/opensource/kyverno"` |  |
| upstream.admissionController.container.image.tag | string | `"v1.18.1"` |  |
| upstream.admissionController.container.image.pullPolicy | string | `"IfNotPresent"` |  |
| upstream.admissionController.container.resources.limits.cpu | string | `"500m"` |  |
| upstream.admissionController.container.resources.limits.memory | string | `"512Mi"` |  |
| upstream.admissionController.container.resources.requests.cpu | string | `"500m"` |  |
| upstream.admissionController.container.resources.requests.memory | string | `"512Mi"` |  |
| upstream.admissionController.container.securityContext.runAsNonRoot | bool | `true` |  |
| upstream.admissionController.container.securityContext.runAsUser | int | `10001` |  |
| upstream.admissionController.container.securityContext.runAsGroup | int | `10001` |  |
| upstream.admissionController.container.securityContext.privileged | bool | `false` |  |
| upstream.admissionController.container.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| upstream.admissionController.container.securityContext.readOnlyRootFilesystem | bool | `true` |  |
| upstream.admissionController.container.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| upstream.admissionController.container.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| upstream.backgroundController.enabled | bool | `true` |  |
| upstream.backgroundController.rbac.create | bool | `true` |  |
| upstream.backgroundController.rbac.serviceAccount.automountServiceAccountToken | bool | `false` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].apiGroups[0] | string | `"networking.k8s.io"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].resources[0] | string | `"ingresses"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].resources[1] | string | `"ingressclasses"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].resources[2] | string | `"networkpolicies"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].verbs[0] | string | `"create"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].verbs[1] | string | `"update"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].verbs[2] | string | `"patch"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[0].verbs[3] | string | `"delete"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].apiGroups[0] | string | `"rbac.authorization.k8s.io"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].resources[0] | string | `"rolebindings"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].resources[1] | string | `"roles"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].verbs[0] | string | `"create"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].verbs[1] | string | `"update"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].verbs[2] | string | `"patch"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[1].verbs[3] | string | `"delete"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].apiGroups[0] | string | `"*"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].resources[0] | string | `"configmaps"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].resources[1] | string | `"resourcequotas"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].resources[2] | string | `"limitranges"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].verbs[0] | string | `"create"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].verbs[1] | string | `"update"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].verbs[2] | string | `"patch"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[2].verbs[3] | string | `"delete"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].apiGroups[0] | string | `"*"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].resources[0] | string | `"serviceaccounts"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].verbs[0] | string | `"get"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].verbs[1] | string | `"list"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].verbs[2] | string | `"watch"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].verbs[3] | string | `"update"` |  |
| upstream.backgroundController.rbac.coreClusterRole.extraResources[3].verbs[4] | string | `"patch"` |  |
| upstream.backgroundController.rbac.clusterRole.extraResources | list | `[{"apiGroups":["*"],"resources":["*"],"verbs":["get","list","watch"]},{"apiGroups":["*"],"resources":["secrets"],"verbs":["create","update","delete"]}]` | Extra resource permissions to add in the cluster role |
| upstream.backgroundController.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.backgroundController.image.repository | string | `"ironbank/opensource/kyverno/kyverno/background-controller"` |  |
| upstream.backgroundController.image.tag | string | `"v1.18.1"` |  |
| upstream.backgroundController.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.backgroundController.podSecurityContext.runAsUser | int | `1000` |  |
| upstream.backgroundController.podSecurityContext.runAsGroup | int | `1000` |  |
| upstream.backgroundController.podSecurityContext.runAsNonRoot | bool | `true` |  |
| upstream.backgroundController.securityContext.runAsNonRoot | bool | `true` |  |
| upstream.backgroundController.securityContext.runAsUser | int | `1000` |  |
| upstream.backgroundController.securityContext.runAsGroup | int | `1000` |  |
| upstream.backgroundController.securityContext.privileged | bool | `false` |  |
| upstream.backgroundController.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| upstream.backgroundController.securityContext.readOnlyRootFilesystem | bool | `true` |  |
| upstream.backgroundController.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| upstream.backgroundController.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| upstream.cleanupController.enabled | bool | `true` |  |
| upstream.cleanupController.rbac.create | bool | `true` |  |
| upstream.cleanupController.rbac.serviceAccount.automountServiceAccountToken | bool | `false` |  |
| upstream.cleanupController.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.cleanupController.image.repository | string | `"ironbank/opensource/kyverno/kyverno/cleanup-controller"` |  |
| upstream.cleanupController.image.tag | string | `"v1.18.1"` |  |
| upstream.cleanupController.image.pullPolicy | string | `"IfNotPresent"` |  |
| upstream.cleanupController.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.cleanupController.podSecurityContext.runAsUser | int | `1000` |  |
| upstream.cleanupController.podSecurityContext.runAsGroup | int | `1000` |  |
| upstream.cleanupController.podSecurityContext.runAsNonRoot | bool | `true` |  |
| upstream.cleanupController.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"privileged":false,"readOnlyRootFilesystem":true,"runAsGroup":1000,"runAsNonRoot":true,"runAsUser":1000,"seccompProfile":{"type":"RuntimeDefault"}}` | Security context for the containers |
| upstream.reportsController.enabled | bool | `true` |  |
| upstream.reportsController.rbac.create | bool | `true` |  |
| upstream.reportsController.rbac.serviceAccount.automountServiceAccountToken | bool | `false` |  |
| upstream.reportsController.rbac.coreClusterRole.extraResources[0].apiGroups[0] | string | `"*"` |  |
| upstream.reportsController.rbac.coreClusterRole.extraResources[0].resources[0] | string | `"*"` |  |
| upstream.reportsController.rbac.coreClusterRole.extraResources[0].verbs[0] | string | `"get"` |  |
| upstream.reportsController.rbac.coreClusterRole.extraResources[0].verbs[1] | string | `"list"` |  |
| upstream.reportsController.rbac.coreClusterRole.extraResources[0].verbs[2] | string | `"watch"` |  |
| upstream.reportsController.rbac.clusterRole.extraResources | list | `[{"apiGroups":["*"],"resources":["*"],"verbs":["get","list","watch"]}]` | Extra resource permissions to add in the cluster role |
| upstream.reportsController.image.defaultRegistry | string | `"registry1.dso.mil"` |  |
| upstream.reportsController.image.repository | string | `"ironbank/opensource/kyverno/kyverno/reports-controller"` |  |
| upstream.reportsController.image.tag | string | `"v1.18.1"` |  |
| upstream.reportsController.image.pullPolicy | string | `"IfNotPresent"` |  |
| upstream.reportsController.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.reportsController.podSecurityContext.runAsUser | int | `1000` |  |
| upstream.reportsController.podSecurityContext.runAsGroup | int | `1000` |  |
| upstream.reportsController.podSecurityContext.runAsNonRoot | bool | `true` |  |
| upstream.reportsController.securityContext.runAsNonRoot | bool | `true` |  |
| upstream.reportsController.securityContext.runAsUser | int | `1000` |  |
| upstream.reportsController.securityContext.runAsGroup | int | `1000` |  |
| upstream.reportsController.securityContext.privileged | bool | `false` |  |
| upstream.reportsController.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| upstream.reportsController.securityContext.readOnlyRootFilesystem | bool | `true` |  |
| upstream.reportsController.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| upstream.reportsController.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| upstream.test.sleep | int | `20` | Sleep time before running test |
| upstream.test.image.registry | string | `"registry1.dso.mil"` |  |
| upstream.test.image.repository | string | `"ironbank/opensource/kyverno/kyverno/readiness-checker"` |  |
| upstream.test.image.tag | string | `"v1.18.1"` |  |
| upstream.test.image.pullPolicy | string | `nil` |  |
| upstream.test.imagePullSecrets[0].name | string | `"private-registry"` |  |
| upstream.test.resources.limits | object | `{"cpu":"100m","memory":"256Mi"}` | Pod resource limits |
| upstream.test.resources.requests | object | `{"cpu":"10m","memory":"64Mi"}` | Pod resource requests |
| upstream.test.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"privileged":false,"readOnlyRootFilesystem":true,"runAsGroup":65534,"runAsNonRoot":true,"runAsUser":65534,"seccompProfile":{"type":"RuntimeDefault"}}` | Security context for the test containers |

## Contributing

Please see the [contributing guide](./CONTRIBUTING.md) if you are interested in contributing.

---

_This file is programatically generated using `helm-docs` and some BigBang-specific templates. The `gluon` repository has [instructions for regenerating package READMEs](https://repo1.dso.mil/big-bang/product/packages/gluon/-/blob/master/docs/bb-package-readme.md)._

