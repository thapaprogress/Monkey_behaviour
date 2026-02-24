# Fix Slack alert to trigger when 2+ monkeys detected
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the current alert logic with multi-monkey detection
old_alert = '''            # --- Logic Updates ---
            if current_risk > risk_thresh:
                 cv2.putText(annotated, f"RISK: {current_risk:.2f}", (50,50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)
                 
                 # Capture Evidence
                 now = time.time()
                 last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
                 if (now - last_time) > 3.0: # Cooldown
                      ev_img = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                      st.session_state.evidence.append({'time': now, 'img': ev_img, 'risk': current_risk})
                      # Trim
                      if len(st.session_state.evidence) > 10: st.session_state.evidence.pop(0)

                      # Slack Trigger
                      if enable_slack:
                          notifier.send_alert(f"⚠️ High Risk Detected! Behavior: {curr_state}, Risk: {current_risk:.2f}")'''

new_alert = '''        # --- Alert Logic: Multi-Monkey Detection ---
        # Trigger alert when 2 or more monkeys detected
        if monkey_count >= 2:
            cv2.putText(annotated, f"ALERT: {monkey_count} MONKEYS DETECTED!", (50, 50), 
                       cv2.FONT_HERSHEY_DUPLEX, 1, (0, 0, 255), 3)
            
            # Capture Evidence
            now = time.time()
            last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
            
            if (now - last_time) > 5.0:  # 5-second cooldown
                ev_img = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                st.session_state.evidence.append({
                    'time': now, 
                    'img': ev_img, 
                    'risk': current_risk,
                    'count': monkey_count
                })
                # Trim to keep last 10
                if len(st.session_state.evidence) > 10: 
                    st.session_state.evidence.pop(0)

                # Slack Alert with Image
                if enable_slack:
                    msg = f"🚨 MULTI-MONKEY ALERT!\\n\\nMonkeys Detected: {monkey_count}\\nBehavior: {curr_state}\\nRisk Score: {current_risk:.2f}"
                    notifier.send_alert(msg, image=annotated)
        
        # Also capture high-risk single monkey events
        elif monkey_count == 1 and current_risk > risk_thresh:
            cv2.putText(annotated, f"HIGH RISK: {current_risk:.2f}", (50, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
            
            now = time.time()
            last_time = st.session_state.evidence[-1]['time'] if st.session_state.evidence else 0
            
            if (now - last_time) > 5.0:
                ev_img = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                st.session_state.evidence.append({
                    'time': now, 
                    'img': ev_img, 
                    'risk': current_risk,
                    'count': 1
                })
                if len(st.session_state.evidence) > 10: 
                    st.session_state.evidence.pop(0)'''

content = content.replace(old_alert, new_alert)

with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed: Slack alerts now trigger on 2+ monkey detection")
