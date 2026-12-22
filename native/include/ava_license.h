#ifndef AVA_LICENSE_EXTENSION_H
#define AVA_LICENSE_EXTENSION_H

#include "ava.h"

#ifdef __cplusplus
extern "C" {
#endif

#define AVA_LICENSE_API_REVISION 1u
enum ava_license_mode {
  AVA_LICENSE_LEGACY, AVA_LICENSE_COMPARE, AVA_LICENSE_ENROLLED, AVA_LICENSE_RECOVERY, AVA_LICENSE_FREE
};
enum ava_license_capability {
  AVA_LICENSE_CORE = 1, AVA_LICENSE_ACE = 2,
  AVA_LICENSE_WORKER = 4, AVA_LICENSE_WORKSPACE = 8
};
enum ava_license_reason {
  AVA_LICENSE_OK, AVA_LICENSE_UNINITIALIZED, AVA_LICENSE_MISSING, AVA_LICENSE_INVALID,
  AVA_LICENSE_UNTRUSTED, AVA_LICENSE_SCOPE, AVA_LICENSE_UNSUPPORTED, AVA_LICENSE_PENDING,
  AVA_LICENSE_EXPIRED, AVA_LICENSE_CAPABILITY, AVA_LICENSE_CONFLICT, AVA_LICENSE_STORAGE,
  AVA_LICENSE_UNAUTHORIZED, AVA_LICENSE_CLOCK, AVA_LICENSE_CAPACITY, AVA_LICENSE_PRINCIPAL,
  AVA_LICENSE_INTERNAL, AVA_LICENSE_REVOKED, AVA_LICENSE_COVERAGE
};

/* Separate, additive API. Licensed packages return AVA_ERR_UNSUPPORTED. */
typedef struct ava_core_usage {
  uint64_t row_limit, used, reserved, remaining;
} ava_core_usage;
ava_status ava_core_usage_get(ava_core_usage *out, size_t bytes);

typedef struct ava_license_snapshot {
  uint32_t mode, reason, last_refresh, catalog_revision;
  uint64_t generation;
  int64_t valid_from, valid_until;
  uint32_t capabilities, active_person_limit;
} ava_license_snapshot;

typedef struct ava_license_open_opts {
  uint32_t struct_size, revision;
  uint32_t required_capabilities; /* zero selects core */
} ava_license_open_opts;

/* All storage belongs to the caller. Status reports the current reason even
   when unavailable. The two administrative calls require the provisioning UID.
   Staging returns a 64-character reference plus a terminating NUL.
   All other byte inputs have explicit lengths and exclude a terminating NUL. */
typedef struct ava_license_api {
  uint32_t struct_size, revision;
  ava_status (*session_open_checked)(const ava_session_opts_v2 *, const ava_license_open_opts *,
                                     ava_session_t **out, uint32_t *reason);
  ava_status (*license_status)(ava_license_snapshot *out, size_t bytes, size_t *required);
  ava_status (*license_check)(uint32_t capabilities, uint32_t *reason);
  ava_status (*license_stage)(const char *grant, size_t length, char *reference,
                              size_t bytes, size_t *required, uint32_t *reason);
  ava_status (*license_activate)(const char *reference, size_t length, uint64_t expected,
                                 const char *transaction, size_t transaction_length,
                                 uint64_t *generation, uint32_t *reason);
} ava_license_api;

ava_status ava_license_api_get(uint32_t revision, ava_license_api *out, size_t bytes, size_t *required);

#ifdef __cplusplus
}
#endif
#endif
