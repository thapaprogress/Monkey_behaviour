#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys

# Read the file
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the insertion point (after the slack trigger block)
search_str = '''                   # Slack Trigger
                   if enable_slack:
                       msg = f"⚠️ *{reason}* detected!\\nCount: {monkey_count}\\nBehavior: {curr_state}\\nRisk: {current_risk:.2f}"
                       notifier.send_alert(msg, image=annotated)

if __name__ == "__main__":'''

replacement_str = '''                   # Slack Trigger
                   if enable_slack:
                       msg = f"⚠️ *{reason}* detected!\\nCount: {monkey_count}\\nBehavior: {curr_state}\\nRisk: {current_risk:.2f}"
                       notifier.send_alert(msg, image=annotated)

        # --- UI Updates ---
        st_frame.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), width='stretch')
        st_gauge.plotly_chart(create_risk_gauge(current_risk), width='stretch', key=f"g_{time.time()}")
        
        st_metric_behavior.metric("Detected State", curr_state)
        st_metric_risk.metric("Risk Score", f"{current_risk:.2f}")

        # Tab: Evidence Gallery
        if st.session_state.evidence:
            with st_evidence_gallery:
                st.markdown(f"**📸 Total Evidence Captured:** {len(st.session_state.evidence)}")
                recents = st.session_state.evidence[::-1][:6]  # Show 6 most recent
                cols = st.columns(3)
                for i, ev in enumerate(recents):
                    col_idx = i % 3
                    with cols[col_idx]:
                        st.image(ev['img'], caption=f"Risk: {ev['risk']:.2f}", use_column_width=True)
    
    cap.release()

if __name__ == "__main__":'''

# Replace
if search_str in content:
    content = content.replace(search_str, replacement_str)
    with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✓ Successfully added UI update code")
else:
    print("✗ Could not find insertion point")
    sys.exit(1)
