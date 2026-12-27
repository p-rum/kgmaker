# Local safeguard evidence fixture

This intentionally small application contains an ordinary managed Spring MVC
controller, a profile-gated method-security policy and a request DTO with a
field constraint. The second fixture field is merely named `tenantId`; its
name does not establish tenant isolation. Static inspection uses an explicitly
prepared compiler classpath and an explicit component-scan/profile capture.
The optional approved runtime test uses MockMvc in-process, with no listener,
external service or deployment, and is separate from static safeguard evidence.
The fixture does not establish coverage of arbitrary applications or their
security configuration.
