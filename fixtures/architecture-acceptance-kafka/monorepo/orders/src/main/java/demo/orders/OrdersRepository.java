package demo.orders;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

@Entity
@Table(name = "orders")
class StoredOrder {
    @Id Long id;
}

@Repository
public interface OrdersRepository extends JpaRepository<StoredOrder, Long> {
    @Query(value = "select * from orders", nativeQuery = true)
    java.util.List<StoredOrder> readOrders();
}
