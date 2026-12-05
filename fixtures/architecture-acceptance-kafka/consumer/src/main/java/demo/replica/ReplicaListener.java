package demo.replica;

import org.springframework.kafka.annotation.KafkaListener;

public class ReplicaListener {
    @KafkaListener(id = "replica-beta", topics = {"orders.created"}, groupId = "orders-index")
    public void consumeBeta(String payload) {
    }
}
