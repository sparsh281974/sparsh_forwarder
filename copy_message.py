import time
import asyncio
from telethon import TelegramClient, events

class TelegramForwarder:
    def __init__(self, api_id, api_hash, phone_number):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone_number = phone_number
        self.client = TelegramClient('session_' + phone_number, api_id, api_hash)
        self.message_to_forward = None
        self.forwarding_active = False
        self.source_chat_id = None
        self.destination_channel_ids = []

    async def list_chats(self):
        await self.client.connect()

        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.phone_number)
            await self.client.sign_in(self.phone_number, input('Enter the code: '))

        dialogs = await self.client.get_dialogs()
        with open(f"chats_of_{self.phone_number}.txt", "w", encoding='utf-8') as chats_file:
            for dialog in dialogs:
                print(f"Chat ID: {dialog.id}, Title: {dialog.title}")
                chats_file.write(f"Chat ID: {dialog.id}, Title: {dialog.title} \n")

        print("List of groups printed successfully!")

    async def ask_for_message(self, time_interval):
        await self.client.connect()

        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.phone_number)
            await self.client.sign_in(self.phone_number, input('Enter the code: '))

        await self.client.send_message(self.source_chat_id, "Please send a message to forward.")

        @self.client.on(events.NewMessage(chats=self.source_chat_id))
        async def handler(event):
            self.message_to_forward = event.message.message
            print(f"New message to forward: {self.message_to_forward}")

            if not self.forwarding_active:
                self.forwarding_active = True
                while True:
                    await self._send_to_destinations(self.destination_channel_ids, self.message_to_forward)
                    await asyncio.sleep(time_interval)

        # Keep the client running
        await self.client.run_until_disconnected()

    async def _send_to_destinations(self, destination_channel_ids, message_text):
        for destination_channel_id in destination_channel_ids:
            try:
                await self.client.send_message(destination_channel_id, message_text)
                print(f"Message copied to channel ID: {destination_channel_id}")
            except Exception as e:
                print(f"Failed to send message to {destination_channel_id}: {e}")

    def load_configuration(self):
        try:
            with open("config.txt", "r") as file:
                lines = file.readlines()
                self.source_chat_id = int(lines[0].strip())
                self.destination_channel_ids = list(map(int, lines[1].strip().split(',')))
        except FileNotFoundError:
            print("Configuration file not found. Please set the source and destination chat IDs.")
            self.source_chat_id = None
            self.destination_channel_ids = []

    def save_configuration(self):
        with open("config.txt", "w") as file:
            file.write(f"{self.source_chat_id}\n")
            file.write(','.join(map(str, self.destination_channel_ids)) + '\n')

def read_credentials():
    try:
        with open("credentials.txt", "r") as file:
            lines = file.readlines()
            api_id = lines[0].strip()
            api_hash = lines[1].strip()
            phone_number = lines[2].strip()
            return api_id, api_hash, phone_number
    except FileNotFoundError:
        print("Credentials file not found.")
        return None, None, None

def write_credentials(api_id, api_hash, phone_number):
    with open("credentials.txt", "w") as file:
        file.write(api_id + "\n")
        file.write(api_hash + "\n")
        file.write(phone_number + "\n")

async def main():
    api_id, api_hash, phone_number = read_credentials()

    if api_id is None or api_hash is None or phone_number is None:
        api_id = input("Enter API ID: ")
        api_hash = input("Enter API Hash: ")
        phone_number = input("Enter Phone Number: ")
        write_credentials(api_id, api_hash, phone_number)

    forwarder = TelegramForwarder(api_id, api_hash, phone_number)

    forwarder.load_configuration()

    while True:
        print("\nChoose an option:")
        print("1. List Chats")
        print("2. Update Source Chat")
        print("3. Update Destination Chats")
        print("4. Start Forwarding Message")
        print("5. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":
            await forwarder.list_chats()
        elif choice == "2":
            forwarder.source_chat_id = int(input("Enter the new source chat ID: "))
            print("source set successfully !")
            forwarder.save_configuration()
        elif choice == "3":
            destination_ids = input("Enter new destination chat IDs (comma separated): ")
            print("destinatin set successfully !")
            forwarder.destination_channel_ids = list(map(int, destination_ids.split(',')))
            forwarder.save_configuration()
        elif choice == "4":
            time_interval = int(input("Enter the time interval in seconds (e.g., 60 for 1 minute): "))
            print ("check the source group for message and set the message !")
            await forwarder.ask_for_message(time_interval)
        elif choice == "5":
            print("Exiting the program.")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    asyncio.run(main())