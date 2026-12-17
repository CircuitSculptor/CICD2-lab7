# CICD-2 Lab

> Lab 7 — Using Message Queues with RabbitMQ

## Repository Structure

```text
CICD2-lab7/
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── worker.py
├── compose.yaml
├── requirements.txt
├── lab7-observations.txt
├── README.md
└── .gitignore
```

## Lab Observations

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