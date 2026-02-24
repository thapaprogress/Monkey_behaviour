# Add missing UI code
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the line with "notifier.send_alert"
insert_idx = None
for i, line in enumerate(lines):
    if 'notifier.send_alert(msg, image=annotated)' in line:
        insert_idx = i + 1
        break

if insert_idx:
    # Insert the UI update code
    ui_code = '''
        # --- UI Updates ---
        st_frame.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB), width='stretch')
        st_gauge.plotly_chart(create_risk_gauge(current_risk), width='stretch', key=f"g_{time.time()}")
        
        st_metric_behavior.metric("Detected State", curr_state)
        st_metric_risk.metric("Risk Score", f"{current_risk:.2f}")

        # Tab: Evidence Gallery
        if st.session_state.evidence:
            with st_evidence_gallery:
                st.markdown(f"**Total Evidence: {len(st.session_state.evidence)}**")
                recents = st.session_state.evidence[::-1][:6]
                cols = st.columns(3)
                for i, ev in enumerate(recents):
                    col_idx = i % 3
                    with cols[col_idx]:
                        st.image(ev['img'], caption=f"Risk: {ev['risk']:.2f}", use_column_width=True)
    
    cap.release()

'''
    lines.insert(insert_idx, ui_code)
    
    with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print("SUCCESS")
else:
    print("FAILED")
