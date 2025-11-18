from configparser import ConfigParser
from subprocess import Popen, PIPE
import time
import psutil
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


# Read config.ini
class Configuration:
    def __init__(self):
        config = ConfigParser()
        config.read("config.ini")
        self.token = config.get("Slack", "Token")
        self.channel = config.get("Slack", "Channel")
        self.users = config.get("Slack", "Users").replace(",", " ")
        self.services = config.get("Services", "Services").replace(" ", "").split(",")
        self.attempts = int(config.get("Services", "Attempts"))


configuration = Configuration()
black_list = []


def main():
    while True:
        ram = psutil.virtual_memory().percent
        cpu = psutil.cpu_percent()
        services_watched = watch_services()

        for service, status in services_watched.items():
            if service in black_list:
                if return_code(f"systemctl is-active {service}") == 0:
                    black_list.remove(service)
                else:
                    continue

            if status != 0:
                send_message(
                    f":large_blue_circle: Dear Human, "
                    f"service *{service}* has stopped!\n"
                    f"CPU load: {cpu}%. RAM load: {ram}%."
                )
                restart(service)

        time.sleep(30)


# Check the status of a service
def return_code(command):
    process = Popen(command, stderr=PIPE, stdin=PIPE, stdout=PIPE, shell=True)
    process.communicate()
    return process.returncode


# Create a dictionary with the services and their status
def watch_services():
    watched = {}
    for service in configuration.services:
        command = f"systemctl status {service}"
        status = return_code(command)

        if status == 4:
            raise SystemExit(f"Service {service} is not enabled!")

        watched[service] = status

    return watched


# Remove a blacklisted service if it is running again
def update_black_list(service):
    command = f"systemctl status {service}"
    if return_code(command) == 0:
        black_list.remove(service)


# Send message to the Slack channel
def send_message(text):
    client = WebClient(token=configuration.token)
    try:
        client.chat_postMessage(channel=configuration.channel, text=text)
    except SlackApiError as e:
        print(f"Error sending message to Slack: {e.response['error']}")


# Try to restart the service. Don't forget to edit /etc/sudoers:
# sudo visudo
# <user>    ALL = NOPASSWD:     /bin/systemctl restart <service>
# https://www.cyberciti.biz/faq/linux-unix-running-sudo-command-without-a-password/
def restart(unit):
    send_message("Attempting restart...")
    command = f"sudo systemctl restart {unit}"  # sudo needs password

    for attempt in range(configuration.attempts):
        returncode = return_code(command)
        status = return_code(f"systemctl is-active {unit}")

        if returncode == 0 and status == 0:
            send_message(
                f":white_circle: Successfully restarted *{unit}*! "
                f"You owe me. Love, your Server."
            )
            return
        else:
            send_message(f"Failed to restart {unit}.")
            if attempt + 1 == configuration.attempts:
                send_message(
                    f":red_circle: {configuration.users} "
                    f"Restart failed {attempt + 1} times. No more "
                    f"restarts will be attempted. Please log in to "
                    f"the server and restart *{unit}* manually. "
                    f"I am so sorry. Love, your Server."
                )
                black_list.append(unit)


if __name__ == "__main__":
    main()
