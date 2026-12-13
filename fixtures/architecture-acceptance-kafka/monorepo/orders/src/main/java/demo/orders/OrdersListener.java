package demo.orders;

import org.springframework.kafka.annotation.KafkaListener;

public class OrdersListener {
    @KafkaListener(id = "orders-alpha", topics = {"orders.created"}, groupId = "orders-index")
    public void consumeAlpha(String payload) {
    }
}
