ENV variables needed: 

AZURE_TENANT_ID        =  Which Azure organization (directory)
AZURE_CLIENT_ID        =  Which app is making the request  
AZURE_CLIENT_SECRET    =  Proves the app is who it says it is
AZURE_SUBSCRIPTION_ID  =  Which subscription to pull costs from
GOOGLE_CHAT_WEBHOOK    =   Where to send the notification

Requirements:
requests - 2.31.0
python-dotenv - 1.0.0
