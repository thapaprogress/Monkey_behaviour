import time
import os
import cv2
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import sys
import threading

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class SlackNotifier:
    def __init__(self):
        self.token = config.SLACK_TOKEN
        self.channel = config.SLACK_CHANNEL
        self.client = None
        self.last_alert_time = 0
        self.cooldown = config.ALERT_COOLDOWN
        
        if self.token:
            try:
                self.client = WebClient(token=self.token)
                # Verify auth
                self.client.auth_test()
                print("Slack Client Initialized Successfully.")
            except SlackApiError as e:
                print(f"Error initializing Slack client: {e.response['error']}")
                self.client = None
        else:
            print("Warning: SLACK_BOT_TOKEN not found in environment variables.")

    def send_alert(self, message, image=None, monkey_count=1, risk_score=0.0):
        """
        Sends a message to Slack if conditions are met.
        Conditions:
        - Risk Score > Threshold OR
        - Monkey Count >= 2 (Crowd detected)
        """
        if self.client is None:
            print(f"[MOCK ALERT] Count: {monkey_count}, Risk: {risk_score:.2f} | {message}")
            return
            
        # Conditional Logic
        is_high_risk = risk_score > config.RISK_THRESHOLD
        is_crowd = monkey_count >= 2
        
        # Only send if dangerous or crowd
        if not (is_high_risk or is_crowd):
            return

        current_time = time.time()
        if current_time - self.last_alert_time < self.cooldown:
            return # Cooldown active

        self.last_alert_time = current_time
        
        # Enrich Message
        if is_crowd:
            message = f"🚨 *CROWD DETECTED ({monkey_count} Monkeys)* 🚨\n" + message
        if is_high_risk:
            message = f"⚠️ *HIGH RISK BEHAVIOR* ⚠️\n" + message
        
        # Thread the upload
        threading.Thread(target=self._send_thread, args=(message, image)).start()

    def _send_thread(self, message, image):
        try:
            if image is not None:
                # Encode image to bytes
                success, encoded_image = cv2.imencode('.jpg', image)
                if success:
                    image_bytes = encoded_image.tobytes()
                    self.client.files_upload_v2(
                        channel=self.channel,
                        file=image_bytes,
                        filename="monkey_alert.jpg",
                        initial_comment=message
                    )
                else:
                    self.client.chat_postMessage(channel=self.channel, text=message)
            else:
                self.client.chat_postMessage(channel=self.channel, text=message)
                
            print("Alert sent to Slack.")
            
        except SlackApiError as e:
            print(f"Error sending alert: {e.response['error']}")
        except Exception as e:
            print(f"Unexpected error in alert thread: {e}")
