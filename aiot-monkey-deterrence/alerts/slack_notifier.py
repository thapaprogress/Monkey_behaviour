import cv2
import numpy as np
import threading
import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

class SlackNotifier:
    def __init__(self, webhook_url=None, channel="#general"):
        # webhook_url argument is actually treated as the token in this app context
        self.token = webhook_url or os.getenv("SLACK_BOT_TOKEN")
        self.channel = channel
        self.client = None
        
        if self.token and self.token.startswith("xoxb-"):
            try:
                self.client = WebClient(token=self.token)
            except Exception as e:
                print(f"[Slack] Client Init Error: {e}")
        else:
            print("[Slack] Warning: No valid Bot Token (xoxb-...) provided. Alerts may fail.")

    def send_alert(self, message, image=None, monkey_count=0, risk_score=0.0):
        """
        Send alert to Slack. Runs in a separate thread to avoid blocking the UI.
        """
        if not self.client:
            print("[Slack] No valid client. Skipping alert.")
            return

        t = threading.Thread(target=self._send_payload, args=(message, image))
        t.start()

    def _send_payload(self, message, image=None):
        try:
            if image is not None:
                try:
                    # Encode image to memory buffer
                    retval, buffer = cv2.imencode('.jpg', image)
                    
                    # Upload using v2 method (files_upload_v2)
                    response = self.client.files_upload_v2(
                        channel=self.channel,
                        file=buffer.tobytes(),
                        filename="evidence.jpg",
                        title=message,
                        initial_comment=message
                    )
                    print(f"[Slack] Image Upload Success: {response.get('ok')}")
                    return # Success
                    
                except SlackApiError as e:
                    print(f"[Slack] Image upload failed: {e.response['error']}. Falling back to text.")
                    message += f"\n(Image upload failed: {e.response['error']})"
                except Exception as e:
                    print(f"[Slack] Image processing error: {e}. Falling back to text.")
                    message += f"\n(Image error: {str(e)})"

            # Fallback or Text-Only
            self.client.chat_postMessage(
                channel=self.channel,
                text=message
            )
            print(f"[Slack] Sent text: {message}")
            
        except SlackApiError as e:
            print(f"[Slack] Text send failed: {e.response['error']}")
        except Exception as e:
            print(f"[Slack] Unexpected error: {e}")
