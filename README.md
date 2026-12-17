# CICD-2 Labs 7 and 8 — RabbitMQ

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

## Lab 8 — Fanout and topic routing

### Run the listener

From the repository root, activate your Python environment, run `python -m pip install -r requirements.txt` and start RabbitMQ with `docker compose up -d`. Set this value in a local, untracked `.env` file.

```dotenv
RABBIT_URL=amqp://labuser:labpass@localhost:5672/
```

Open [RabbitMQ Management](http://localhost:15672) or the private forwarded port 15672 in Codespaces. Sign in with `labuser` and `labpass`. On a fresh broker, create the durable exchanges, durable classic queues and bindings described below in Management.

Run each subscriber in a separate terminal. Stop listeners with Ctrl+C before measuring Ready counts.

```bash
python app/event_listener.py lab8.notify
python app/event_listener.py lab8.analytics
```

**Why does one listener work for every queue?** The command-line argument selects the queue, defaulting to `lab8.notify`. RabbitMQ handles routing, and the listener prints the routing key and body, then acknowledges each successful delivery.

### A. Fanout

Both `lab8.notify` and `lab8.analytics` were bound to the fanout exchange `lab8.order_events` with empty routing keys. Publishing `{"event":"OrderCreated","order_id":201}` with both listeners stopped raised Ready from 0 to 1 in each queue.

![RabbitMQ Management shows one Ready message in both lab8.analytics and lab8.notify](docs/fanout.png)

**How does fanout differ from two workers sharing a queue?** Workers on one queue compete for each delivery. Fanout gives every bound queue its own copy, so both services received orders 201 and 202.

**What happened when Analytics stopped?** Notification processed order 203 immediately while Analytics Ready rose from 0 to 1. Restarting Analytics delivered order 203 and returned Ready to 0.

**Why use fanout here?** Both services need every order event, so the publisher can broadcast without choosing a routing key.

### B. Topic routing

I published `{"source":"Lab8"}` six times to the topic exchange `lab8.topic_events`, changing only the routing key. With listeners stopped and before adding Audit, the predictions matched the deliveries.

| Routing key | `lab8.orders` (`order.*`) | `lab8.payments` (`payment.#`) |
| --- | --- | --- |
| `order.created` | Yes | No |
| `order.cancelled` | Yes | No |
| `payment.success` | No | Yes |
| `payment.failed.card` | No | Yes |
| `order.created.online` | No | No |
| `payment` | No | Yes |
| **Ready** | **2** | **3** |

**How do `order.*` and `order.#` differ?** The star matches exactly one word after `order`, while the hash matches zero or more. Only `order.#` matches `order.created.online`.

### C. Audit subscriber

After draining Orders and Payments, I bound `lab8.audit` to both `order.#` and `payment.#`. The screenshot shows all four bindings.

![RabbitMQ Management shows both Audit patterns and the Orders and Payments bindings on lab8.topic_events](docs/topic-bindings.png)

Publishing `order.updated`, `payment.failed.card` and `order.created.online` gave Audit **3 Ready**, Orders **1** and Payments **1**. Running `python app/event_listener.py lab8.audit` printed all three keys and left the other two queues' copies available.

**Can two matching bindings duplicate a message in the same queue?** RabbitMQ routes a single publication to that queue once, even if both `order.*` and `order.#` match.

**What if the binding is created later?** The exchange only routes to matching destinations at publish time. Audit received no earlier events when its bindings were added.

### Dead lettering

**What is a poison message?** A poison message repeatedly fails processing, for example when a consumer expects JSON and receives malformed input. Immediate retries can repeat the same failure indefinitely.

**Why configure a dead-letter route?** The application can reject a failed delivery with `requeue=false`. To retain it for inspection, the source queue needs a dead-letter exchange with a binding that routes the message to a destination queue.

**Optional expiry test.** I set `x-message-ttl` to `5000` ms and `x-dead-letter-exchange` to `lab8.dlx` on `lab8.expiring`. With consumers stopped, a message published through the default exchange expired and reached `lab8.dead` through the fanout binding, raising Ready from 0 to 1. Expiry depends on time in the queue. The consumer must identify malformed input and decide whether to reject it.

When finished, stop the listeners with Ctrl+C and run `docker compose stop`. Use `docker compose up -d` to restart RabbitMQ.

## Lab 7 — Using message queues with RabbitMQ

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
