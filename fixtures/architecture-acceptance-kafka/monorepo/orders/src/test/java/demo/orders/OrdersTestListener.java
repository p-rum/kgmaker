package demo.orders;

import org.springframework.kafka.annotation.KafkaListener;

public class OrdersTestListener {
    @KafkaListener(id = "orders-test", topics = {"orders.created"}, groupId = "orders-index")
    public void consumeTest(String payload) {
    }
}
