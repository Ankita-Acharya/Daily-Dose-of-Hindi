Daily Dose of Hindi is a service where the cron job runs every day at 10 AM. the program fetches a random word from a Google Spread Sheet, and displayed as Telegram message.

Steps how Daily Dose of Hindi was created:
Step 1:
Telegram
Open a @BotFather chat in Telegram and create a /newbot

Step 2:
Words in Googlesheet
- add columns: word, meaning, sentence example, audio link

Step 3:
set up Google sheet API
- create a project in Google console and enable Google Sheet API
- download JSON creds
- share it with the service account email

Step 4:
 code to get telegram token, chat id, creds, spreadsheet
 create a send_daily_word function to send words (check the code in hindi_word_bot.py)
 
Step 5. Test
Step 6. Host
