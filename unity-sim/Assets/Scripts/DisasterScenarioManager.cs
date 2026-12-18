using UnityEngine;

namespace LunaSim
{
    /// <summary>
    /// Runs the 5m2 Earthquake and Fire disaster training scenarios and logs events to TelemetryRecorder.
    /// Keys: [1] Earthquake, [2] Fire, [E] Interact, [C/Ctrl] Crouch, [F9] Export JSON.
    /// </summary>
    public class DisasterScenarioManager : MonoBehaviour
    {
        public WalkModeController player;
        public TelemetryRecorder recorder;

        [Header("Scene References")]
        public Transform deskSafeAnchor;
        public Transform windowHazardAnchor;
        public GameObject fireVisualRoot;
        public GameObject smokeLayerVisual;

        [Header("Scenario Parameters")]
        public float earthquakeShakeDuration = 15f;
        public float shakeMagnitude = 0.04f;

        private string _activeScenario = "earthquake";
        private float _scenarioStartTime;
        private bool _shakingActive;
        private bool _shakingStoppedLogged;
        private bool _dropCoverLogged;
        private bool _crouchSmokeLogged;
        private bool _windowClearedLogged;
        private bool _fireExtinguished;
        private bool _doorChecked;
        private bool _sessionCompleted;
        private Vector3 _camBaseLocalPos;
        private InteractableObject _nearbyInteractable;

        private void Start()
        {
            if (player != null && player.cameraTransform != null)
                _camBaseLocalPos = player.cameraTransform.localPosition;

            StartScenario("earthquake");
        }

        public void StartScenario(string scenario)
        {
            _activeScenario = scenario;
            _scenarioStartTime = Time.time;
            _shakingActive = (scenario == "earthquake");
            _shakingStoppedLogged = false;
            _dropCoverLogged = false;
            _crouchSmokeLogged = false;
            _windowClearedLogged = false;
            _fireExtinguished = false;
            _doorChecked = false;
            _sessionCompleted = false;

            if (fireVisualRoot != null) fireVisualRoot.SetActive(scenario == "fire");
            if (smokeLayerVisual != null) smokeLayerVisual.SetActive(scenario == "fire");

            foreach (var obj in FindObjectsByType<InteractableObject>(FindObjectsSortMode.None))
                obj.ResetState();

            if (recorder != null)
            {
                recorder.hazardAnchor = (scenario == "fire" && fireVisualRoot != null)
                    ? fireVisualRoot.transform
                    : windowHazardAnchor;
                recorder.BeginSession(scenario);
            }
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.Alpha1)) StartScenario("earthquake");
            if (Input.GetKeyDown(KeyCode.Alpha2)) StartScenario("fire");

            if (_sessionCompleted || player == null) return;

            float elapsed = Time.time - _scenarioStartTime;

            if (_activeScenario == "earthquake")
            {
                UpdateEarthquake(elapsed);
            }
            else if (_activeScenario == "fire")
            {
                UpdateFire();
            }

            UpdateNearbyInteractable();
            if (_nearbyInteractable != null && Input.GetKeyDown(KeyCode.E))
            {
                _nearbyInteractable.TryInteract(this);
            }
        }

        private void UpdateEarthquake(float elapsed)
        {
            if (_shakingActive && elapsed < earthquakeShakeDuration)
            {
                if (player.cameraTransform != null)
                {
                    Vector3 offset = Random.insideUnitSphere * shakeMagnitude;
                    player.cameraTransform.localPosition = new Vector3(
                        offset.x,
                        (player.IsCrouching ? player.crouchingHeight : player.standingHeight) - 0.1f + offset.y,
                        offset.z
                    );
                }

                if (!_windowClearedLogged && windowHazardAnchor != null)
                {
                    float distWin = Vector3.Distance(player.transform.position, windowHazardAnchor.position);
                    if (distWin > 1.2f)
                    {
                        _windowClearedLogged = true;
                        recorder?.RecordEvent("MOVE_AWAY_FROM_WINDOW", "safe_inner", false, "Window", "Moved away from glass hazard");
                    }
                }

                if (!_dropCoverLogged && player.IsCrouching && deskSafeAnchor != null)
                {
                    float distDesk = Vector3.Distance(player.transform.position, deskSafeAnchor.position);
                    if (distDesk < 1.1f)
                    {
                        _dropCoverLogged = true;
                        recorder?.RecordEvent("DROP_COVER_HOLD", "desk_safe_zone", false, "SturdyDesk", "Crouched next to sturdy desk during tremor");
                    }
                }
            }
            else if (_shakingActive && !_shakingStoppedLogged)
            {
                _shakingActive = false;
                _shakingStoppedLogged = true;
                recorder?.RecordEvent("SHAKING_STOPPED", "room", false, "Room", "Primary tremor ended; safe to evacuate");
            }
        }

        private void UpdateFire()
        {
            if (!_crouchSmokeLogged && player.IsCrouching)
            {
                _crouchSmokeLogged = true;
                recorder?.RecordEvent("CROUCH_BELOW_SMOKE", "center", false, "Room", "Lowered posture below smoke layer");
            }
        }

        private void UpdateNearbyInteractable()
        {
            _nearbyInteractable = null;
            float bestDist = float.MaxValue;
            foreach (var item in FindObjectsByType<InteractableObject>(FindObjectsSortMode.None))
            {
                if (item.oneShot && item.Used) continue;
                float d = Vector3.Distance(player.transform.position, item.transform.position);
                if (d <= item.interactDistance && d < bestDist)
                {
                    bestDist = d;
                    _nearbyInteractable = item;
                }
            }
        }

        public void OnObjectInteracted(InteractableObject item)
        {
            if (item.actionId == "USE_EXTINGUISHER" && _activeScenario == "fire")
            {
                _fireExtinguished = true;
                if (fireVisualRoot != null) fireVisualRoot.SetActive(false);
                recorder?.RecordEvent("USE_EXTINGUISHER", item.zoneName, false, item.displayName, "Applied PASS extinguisher sequence");
                return;
            }

            if (item.actionId == "EVACUATE_EXIT")
            {
                bool prematureEarthquakeExit = (_activeScenario == "earthquake" && _shakingActive);
                if (_activeScenario == "fire" && !_doorChecked)
                {
                    _doorChecked = true;
                    recorder?.RecordEvent("CHECK_DOOR_TEMP", "exit_door", false, item.displayName, "Checked exit door temperature before opening");
                }

                recorder?.RecordEvent(
                    "EVACUATE_EXIT",
                    "exit_door",
                    prematureEarthquakeExit,
                    item.displayName,
                    prematureEarthquakeExit ? "Error: Attempted exit while earthquake shaking was still active" : "Evacuated room safely"
                );
                _sessionCompleted = true;
                recorder?.ExportSession();
                return;
            }

            recorder?.RecordEvent(item.actionId, item.zoneName, false, item.displayName, $"Interacted with {item.displayName}");
        }

        private void OnGUI()
        {
            GUI.Box(new Rect(12, 12, 390, 145), "LUNA 5m2 Disaster Sim (WASD Walk Mode)");
            float elapsed = Time.time - _scenarioStartTime;
            string status = _sessionCompleted ? "COMPLETED (JSON Exported)" : (_shakingActive ? "SHAKING ACTIVE!" : "Active");
            GUI.Label(new Rect(24, 38, 370, 22), $"Scenario: {_activeScenario.ToUpper()} | Time: {elapsed:F1}s | {status}");
            GUI.Label(new Rect(24, 60, 370, 22), $"Posture: {(player != null && player.IsCrouching ? "CROUCHING" : "STANDING")} | Keys: [WASD] Move [C] Crouch [E] Interact");
            GUI.Label(new Rect(24, 82, 370, 22), "Switch: [1] Earthquake  [2] Fire  [F9] Export Telemetry JSON");

            if (_nearbyInteractable != null && !_sessionCompleted)
                GUI.Label(new Rect(24, 106, 370, 24), $">> Press [E] to interact: {_nearbyInteractable.displayName}");

            if (recorder != null && !string.IsNullOrEmpty(recorder.LastExportedPath))
                GUI.Label(new Rect(24, 128, 370, 22), $"Saved: {System.IO.Path.GetFileName(recorder.LastExportedPath)}");
        }
    }
}
