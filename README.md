# CICD-2 Lab

> Lab 8 — RabbitMQ Fanout and Topic Routing

## Repository Structure

```text
CICD2-lab7/
├── app/
│   ├── __init__.py
│   ├── event_listener.py
│   ├── main.py
│   └── worker.py
├── docs/
│   ├── fanout.png
│   └── topic-bindings.png
├── compose.yaml
├── requirements.txt
├── README.md
└── .gitignore
```

## Lab 8 Observations

### What is the difference between two consumers sharing one queue and two queues bound to a fanout exchange?

Two consumers on the same queue share the work. With fanout both `lab8.notify` and `lab8.analytics` received their own copy of orders 201 and 202.

### What did the Ready counts show after publishing order 201 with both listeners stopped?

Ready went from 0 to 1 in both queues after publishing one message to `lab8.order_events`.

![Both fanout queues showing one Ready message](docs/fanout.png)

### What happened when the Analytics listener was stopped?

Notification processed order 203 while Ready increased to 1 in Analytics. When Analytics restarted it processed order 203 and Ready went back to 0.

### Why use fanout for the OrderCreated event?

Both services needed every order so there was no need to choose a routing key.

### What is the difference between `order.*` and `order.#`?

`order.*` matches exactly one word after `order` while `order.#` matches zero or more. For example, `order.created.online` only matches `order.#`.

### What did the Ready counts show after publishing the six routing keys?

Before adding Audit, Ready showed 2 for `lab8.orders` and 3 for `lab8.payments`. The key `order.created.online` matched neither binding.

| Routing key | `order.*` | `payment.#` |
| --- | --- | --- |
| `order.created` | Yes | No |
| `order.cancelled` | Yes | No |
| `payment.success` | No | Yes |
| `payment.failed.card` | No | Yes |
| `order.created.online` | No | No |
| `payment` | No | Yes |

### Why did `event_listener.py` work for different queues without changing the code?

The queue name was passed as a command-line argument and RabbitMQ used the bindings to route each message. The listener printed the routing key and message body for whichever queue it was listening to.

### Why did `lab8.audit` receive messages that `lab8.orders` missed?

Audit was bound to `lab8.topic_events` using both `order.#` and `payment.#`. Ready reached 3 for Audit because it received `order.updated`, `payment.failed.card` and `order.created.online` while Orders only received `order.updated`.

![Topic bindings for Audit, Orders and Payments](docs/topic-bindings.png)

### What happens when two bindings match the same message for one queue?

RabbitMQ puts one copy in the queue even if both `order.*` and `order.#` match.

### What happens to messages published before a queue is bound?

The queue only receives matching messages published after the binding is added. Audit received none of the earlier messages.

### What is a poison message and why does dead lettering need a configured route?

A poison message keeps failing when a consumer tries to process it. If the consumer rejects it without requeuing, RabbitMQ needs a dead-letter exchange bound to a queue to keep the message for inspection.

### What happened when the message expired after 5 seconds?

The message expired in `lab8.expiring` and went through `lab8.dlx` to `lab8.dead` where Ready increased to 1. The message expired because of its time limit, while malformed data would need to be detected and rejected by the consumer.

## Lab 7 Observations

### What is the difference between a producer, a queue and a consumer?

The producer sends orders while the queue holds them and the consumer receives and processes them.

### When the worker was stopped, why did the Ready count increase?

Ready increased because new orders were arriving while no worker was running to process them.

### What changed in RabbitMQ Management while the worker was processing a message?

Ready decreased and Unacked became 1 while Consumers showed 1 until the order was processed and acknowledged.

### What does HTTP 202 Accepted tell the client and what does it not guarantee?

HTTP 202 means the order was accepted and queued but it does not guarantee successful processing.

### Why is await useful when a FastAPI endpoint communicates with RabbitMQ?

`await` lets FastAPI handle other requests while it waits for RabbitMQ to reply.

### What changed with prefetch_count=2? Did the worker process two orders at the same time?

Unacked reached 2 with one worker but it still processed orders one at a time.

### With two consumers using prefetch_count=1, what did the counts show?

Consumers showed 2 and Unacked reached 2 with each worker processing three of the six orders.

### What happened when one worker stopped before acknowledging an order? Why can a message be delivered twice?

After Worker A was forced to stop its order went to Worker B because RabbitMQ had not received its ACK.

### What does an event loop do while an async function awaits a network operation?

The event loop runs other ready tasks while waiting and resumes the paused function when the network reply arrives.
