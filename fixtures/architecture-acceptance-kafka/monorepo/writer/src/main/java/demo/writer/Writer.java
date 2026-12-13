package demo.writer;

import org.springframework.kafka.core.KafkaTemplate;

public class Writer {
    public void publishAlpha(KafkaTemplate<String, String> kafka) {
        kafka.send("orders.created", "alpha");
    }

    public void publishBeta(KafkaTemplate<String, String> kafka) {
        kafka.send("orders.created", "beta");
    }
}
