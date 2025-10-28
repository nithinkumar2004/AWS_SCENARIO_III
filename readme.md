AI Dynamic Pricing Project (AWS, EC2, S3, Flask)

This project implements an AI-driven dynamic pricing model, serving predictions via a Flask API hosted on a private EC2 instance. The entire architecture runs on AWS, leveraging S3 for data storage and a Bastion Host for secure access.

Architecture Overview

S3 Data Lake (ai-dynamic-pricing-lake-yourname): Stores raw transaction data, processed data, and the final trained ML model.

Bastion Host (EC2): A public-facing t2.micro instance that serves as the single, secure SSH entry point.

AI Service (EC2): A t3.small instance in a public subnet (but with locked-down security) that runs the Python Flask API. It does not have an IAM Role and is configured manually with temporary credentials.

Flask API (app.py): The Python application that:

Provides an endpoint (/upload-and-train) to receive CSV data, upload it to S3, trigger a model training pipeline, and save the model.

Provides an endpoint (/predict) to serve price predictions using the trained model.

Front-End (index.html): A static HTML/JS file (run locally) that acts as the user interface for uploading data and querying the API.

Prerequisites

An AWS Account.

Your AWS Access Key ID, Secret Access Key, and Session Token (e.g., from the AWS SSO portal). These are temporary and must be pasted quickly.

An SSH client (like PuTTY for Windows or the built-in ssh on macOS/Linux).

An EC2 SSH Key Pair (.pem file).

Step 1: Set Up S3 Data Lake

Open the AWS S3 console or use the AWS CLI.

Create a new bucket named ai-dynamic-pricing-lake-yourname (replace yourname with your actual name/identifier).

Inside this bucket, create three folders:

models/

processed-data/

raw-transactions/

Step 2: Launch EC2 Instances

Create a Security Group for the Bastion (bastion-sg):

Inbound Rule: Allow SSH (TCP/22) from My IP.

Create a Security Group for the AI Service (aiservice-sg):

Inbound Rule 1: Allow SSH (TCP/22) from Source: bastion-sg (Select the Bastion security group).

Inbound Rule 2: Allow Custom TCP (TCP/5000) from My IP. This allows your browser to reach the Flask app.

Launch the Bastion Host (BastionHost):

AMI: Amazon Linux 2 (or 2023).

Instance Type: t2.micro.

Network: Default VPC, public subnet.

Auto-assign Public IP: Enable.

Security Group: Select bastion-sg.

Key Pair: Select your .pem key.

Launch the AI Service (aiservice):

AMI: Amazon Linux 2 (or 2023).

Instance Type: t3.small.

Network: Default VPC, same public subnet as the Bastion.

Auto-assign Public IP: Enable. (This is crucial for index.html to reach it).

IAM Role: Do NOT attach an IAM role. This is the key part of the scenario.

Security Group: Select aiservice-sg.

Key Pair: Select the same .pem key.

Step 3: Connect to the aiservice Instance

Add your .pem key to your SSH agent to enable forwarding.

ssh-add /path/to/your-key.pem


Connect to the Bastion Host using its Public IP. The -A flag forwards your SSH key.

ssh -A ec2-user@<bastion-public-ip>


From the Bastion's terminal, SSH into the aiservice instance using its Private IP.

ssh ec2-user@<aiservice-private-ip>


You are now connected to the private aiservice machine.

Step 4: Configure AWS Access (Manual Credentials)

Have your temporary AWS credentials (Access Key, Secret Key, Session Token) ready to copy-paste.

On the aiservice instance, run:

aws configure


Paste in your credentials when prompted:

AWS Access Key ID [...]: (Paste your key)

AWS Secret Access Key [...]: (Paste your secret)

Default region name [...]: us-east-1 (or your preferred region)

Default output format [...]: json

Crucially, edit the credentials file to add the session token:

nano ~/.aws/credentials


Your file will look like this:

[default]
aws_access_key_id = YOUR_KEY
aws_secret_access_key = YOUR_SECRET


You MUST add the session token line:

[default]
aws_access_key_id = YOUR_KEY
aws_secret_access_key = YOUR_SECRET
aws_session_token = YOUR_VERY_LONG_TOKEN


Press Ctrl+X, then Y, then Enter to save. Your instance can now talk to S3.

Step 5: Prepare Python Application Environment

On the aiservice instance, install Python and required packages:

sudo yum update -y
sudo yum install python3-pip -y


Create a project directory:

mkdir ~/ai-pricing
cd ~/ai-pricing


Create the requirements.txt file:

nano requirements.txt


Paste the contents of requirements.txt (provided in this project) into the editor. Save and exit.

Install the libraries:

pip3 install -r requirements.txt


Step 6: Create the Python Flask Application

In the ~/ai-pricing directory, create the app.py file:

nano app.py


Paste the entire contents of the app.py file (provided in this project) into the editor.

Important: Find the line BUCKET_NAME = "ai-dynamic-pricing-lake-yourname" and ensure it matches your S3 bucket name.

Save and exit (Ctrl+X, Y, Enter).

Step 7: Run the Application

You are still in the ~/ai-pricing directory on the aiservice instance.

Run the Flask application:

python3 app.py


The terminal will show output, ending with:

* Running on [http://0.0.0.0:5000/](http://0.0.0.0:5000/) (Press CTRL+C to quit)


Your API is now live and waiting for requests.

Step 8: Use the Final AI Price Suggester

On your local machine, open the index.html file (provided in this project) in your web browser.

In the AWS EC2 Console, find your aiservice instance and copy its Public IPv4 address.

In the index.html webpage, paste this address into the first text box, including http:// and the port :5000.

Example: http://54.123.45.67:5000

Step 1: Upload & Train

Click "Choose File" and select the transactions.csv file (provided in this project).

Click "Upload and Train".

Wait a few seconds. A message "Model trained successfully!" will appear.

Step 2: Get Suggestion

Enter the Item SKU: SKU-1003

Enter Current Competitor Price: 567

Click "Suggest New Price".

AI Recommendation

The "Suggested Price" will appear (e.g., $578.41).

This confirms your full-stack AI application is working, from the front-end, to the API, to the model, to the S3 bucket.
