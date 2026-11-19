# kyverno-policies

Policies for [Kyverno](../kyverno) using the `policies.kyverno.io` CEL types
(Kyverno 1.20+). The controller lives in a separate Argo CD app [`../kyverno`](../kyverno) so CRDs exist before policies sync.

New policies ship with `validationActions: [Audit]`. Will later flip to `Deny` after reviewing Policy Reports
([Policy Reporter UI](../policy-reporter): https://policy-reporter.home.chaewon.io/).
