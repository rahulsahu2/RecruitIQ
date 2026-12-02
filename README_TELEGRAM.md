# Telegram Messaging – RecruitIQ v10.6

## Supported recipients
- Private Telegram users (using the numeric chat ID captured after the user interacts with the bot)
- Groups / supergroups
- Channels

## Important Telegram Bot API limitation
The Bot API does not provide a way to address an arbitrary private user by their phone number. A private user needs to interact with/start the bot so RecruitIQ can learn the private chat ID through Telegram updates. The phone-number field in RecruitIQ is therefore only an internal reference.

For groups/channels, the bot must be able to access the chat and must have permission to post messages. Group/channel chat IDs can be discovered with the Sync Chats feature or entered manually.

## Workflow
1. Configure the Telegram Bot Token in Settings.
2. Add the bot to a group/channel, as needed.
3. For a private user, ask them to open/start the bot and send a message.
4. Open **Telegram** in RecruitIQ and click **Sync Chats from Telegram**.
5. Review or edit the discovered recipient.
6. Select one or more recipients and send a message.
7. Review **Message History** for sent/failed status and errors.

## Features
- Recipient directory
- Private user / group / channel types
- Phone/internal reference field
- Sync chats from Telegram updates
- Multi-recipient messaging
- Silent notification option
- Message delivery history
- Per-recipient status and error logging
- Permission-controlled recipient management and sending
