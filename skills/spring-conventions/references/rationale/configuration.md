# Configuration rationale

### CFG-1 Required settings

Failing at startup exposes a missing deployment value before traffic reaches the first request that needs it.

### CFG-2 Safe defaults

A fallback can hide a misspelled variable. An omitted setting is safe only when its intended behavior is defined and exercised.

### CFG-3 Visible settings

Operators need a discoverable list of the properties the application reads. A code-only key is easy to miss when reproducing an environment.

### CFG-4 Consistent time zones

A timestamp can cross a date boundary between persistence, JSON and application code if each layer interprets local time differently.

### CFG-5 Timeouts

A missing timeout is found during the other side's outage, when every request thread is already waiting on it. Declaring each one as a property makes the wait a reviewed number per environment instead of whatever the library ships.

### CFG-6 Unused settings

An unused field presents a control that operators can change without affecting the running service.

### CFG-7 Registration

A properties type that is never registered may fail only when a consuming bean is created. Central registration makes the active set visible during startup review.

A shared module's class belongs to an optional feature, so it is registered with that feature.

### CFG-8 Properties location

Grouping bound settings separates deployment inputs from runtime state. A typed value object makes a complete configuration easy to construct in a binding test.

A shared module is split by feature, and a common `config/` package there would separate each class from its only consumer.

### CFG-9 Default ownership

Two defaults can disagree when a test constructs a settings object directly while a deployed instance binds the same value from YAML.

### CFG-10 List binding

Manual splitting adds local rules for whitespace, empty entries and escaping. A typed list keeps consumers on the same binding behavior.

### CFG-11 Duration units

An unqualified number can change from milliseconds to seconds at a call boundary. Typed binding with an explicit unit preserves the meaning of existing environment values.

### CFG-12 Configuration scope

Each exposed property creates another deployment combination to maintain. A value shared by every environment can change with the code that relies on it.
