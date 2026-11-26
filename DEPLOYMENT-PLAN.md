# Geo-Zone deployment plan

This is an independent K3s-based service. It is not bundled into the
other appliance product, but it follows the same operational shape: a pinned
container/image set, Helm deployment, Traefik ingress, target-generated
secrets, persistent storage and explicit removal.

## Standalone profile

The first profile contains only:

- auth/UI gateway;
- PostgreSQL/PostGIS;
- PostgREST;
- SuperTokens Core;
- K3s Traefik ingress;
- a local PostgreSQL backup CronJob.

The profile and package list are defined in `config/catalog.ml`. There is no
per-service enabled state. The runtime configuration supplies the hostname,
certificate paths and other target-specific values.

## Installation flow

1. Validate and package the checked-in source on the workstation.
2. Build the amd64 auth/UI gateway image on the configured build host and
   publish it to the configured registry with an immutable digest.
3. Install the pinned K3s release if the target has no K3s, configuring its
   registry pull credentials without storing them in the package.
4. Create the application database/init ConfigMap and target-generated secrets.
5. Create the TLS Secret from the operator-supplied certificate and key.
6. Install or upgrade the Helm chart using the published gateway digest and
   wait for PostgreSQL, SuperTokens and the gateway
   readiness checks.

Traefik is the only public ingress. SuperTokens Core and PostgreSQL are
ClusterIP services and are never exposed directly.

## Authentication

SuperTokens Core is packaged explicitly as a deployment component. The
auth/UI gateway uses the SuperTokens SDK and connects to Core through the
private Kubernetes service. It validates employee sessions and creates
short-lived PostgREST JWTs with reader/editor roles.

The same gateway contract can later point at a remote shared SuperTokens Core
by changing runtime configuration. The bundled profile remains self-contained.

## Data and availability

PostGIS is the system of record for boundaries and spatial calculations. The
first deployment uses one persistent PostgreSQL instance and a local backup
PVC. This is restart resilience, not HA. A later profile can add multiple
gateway/API replicas, a load balancer, HA PostgreSQL and replicated storage.

Do not claim HA until database failover, storage recovery and authentication
key recovery have been tested.
