package example;

import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;

@Configuration
@Profile("guarded")
@EnableMethodSecurity(proxyTargetClass = true, prePostEnabled = true)
public class MethodSecurityConfig { }
