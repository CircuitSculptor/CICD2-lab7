import asyncio
import os
import sys
import aio_pika
from dotenv import load_dotenv

load_dotenv()
RABBIT_URL = os.getenv("RABBIT_URL")

# Use lab8.notify if no queue name is given
QUEUE_NAME = sys.argv[1] if len(sys.argv) > 1 else "lab8.notify"

async def main():
    if not RABBIT_URL:
        raise SystemExit("Set RABBIT_URL in .env before starting the listener.")

    connection = await aio_pika.connect_robust(RABBIT_URL)
    async with connection:
        channel = await connection.channel()

        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        print(f"Listening to {QUEUE_NAME}...")

        # Listen for messages arriving in the queue
        async with queue.iterator() as messages:
            async for message in messages:
                # Acknowledge the message after printing it
                async with message.process():
                    # Print the routing key and decode the message body
                    print(message.routing_key, message.body.decode())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
