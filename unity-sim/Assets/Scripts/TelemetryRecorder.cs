using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace LunaSim
{
    [Serializable]
    public class RoomSizeData
    {
        public float width = 2.24f;
        public float depth = 2.24f;
        public float height = 2.6f;
    }

    [Serializable]
    public class TelemetryEventData
    {
        public float t_sec;
        public string action_id;
        public string zone;
        public bool is_error;
        public string target_object;
        public string details;
    }

    [Serializable]
    public class PoseSampleData
    {
        public float t_sec;
        public float x;
        public float y;
        public float z;
        public float yaw_deg;
        public float pitch_deg;
        public bool is_crouching;
        public float speed_mps;
        public float hazard_distance_m;
    }

    [Serializable]
    public class TelemetrySessionData
    {
        public string schema_version = "1.0.0";
        public string session_id;
        public string user_id = "student_demo_01";
        public string scenario = "earthquake";
        public string control_mode = "wasd_walk";
        public RoomSizeData room_size_m = new RoomSizeData();
        public string started_at_utc;
        public float duration_sec;
        public List<TelemetryEventData> events = new List<TelemetryEventData>();
        public List<PoseSampleData> pose_samples = new List<PoseSampleData>();
    }

    /// <summary>
    /// Records player pose (5 Hz) and discrete action events into JSON matching
    /// data/schemas/telemetry_session.schema.json for Python Scoring Engine & Feature Extraction.
    /// </summary>
    public class TelemetryRecorder : MonoBehaviour
    {
        public WalkModeController player;
        public Transform hazardAnchor;
        public float sampleIntervalSec = 0.2f; // 5 Hz

        public string LastExportedPath { get; private set; }
        public bool IsRecording { get; private set; }

        private TelemetrySessionData _session;
        private float _startTime;
        private float _nextSampleTime;

        public void BeginSession(string scenarioName, string userId = "student_demo_01")
        {
            _session = new TelemetrySessionData
            {
                session_id = $"{scenarioName}_{DateTime.UtcNow:yyyyMMdd_HHmmss}",
                user_id = userId,
                scenario = scenarioName,
                started_at_utc = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")
            };
            _startTime = Time.time;
            _nextSampleTime = 0f;
            IsRecording = true;
            RecordEvent("SIM_START", "center", false, "Room", $"Started {scenarioName} simulation");
        }

        public void RecordEvent(string actionId, string zone, bool isError, string targetObject, string details = "")
        {
            if (!IsRecording || _session == null) return;

            _session.events.Add(new TelemetryEventData
            {
                t_sec = (float)Math.Round(Time.time - _startTime, 2),
                action_id = actionId,
                zone = zone,
                is_error = isError,
                target_object = targetObject,
                details = details
            });
        }

        private void Update()
        {
            if (!IsRecording || _session == null || player == null) return;

            float elapsed = Time.time - _startTime;
            if (elapsed >= _nextSampleTime)
            {
                _nextSampleTime = elapsed + sampleIntervalSec;
                Vector3 pos = player.transform.position;
                float hazardDist = hazardAnchor != null
                    ? Vector3.Distance(pos, hazardAnchor.position)
                    : 0f;

                _session.pose_samples.Add(new PoseSampleData
                {
                    t_sec = (float)Math.Round(elapsed, 2),
                    x = (float)Math.Round(pos.x, 3),
                    y = (float)Math.Round(player.IsCrouching ? player.crouchingHeight : player.standingHeight, 2),
                    z = (float)Math.Round(pos.z, 3),
                    yaw_deg = (float)Math.Round(player.YawDeg, 1),
                    pitch_deg = (float)Math.Round(player.PitchDeg, 1),
                    is_crouching = player.IsCrouching,
                    speed_mps = (float)Math.Round(player.CurrentSpeedMps, 2),
                    hazard_distance_m = (float)Math.Round(hazardDist, 2)
                });
            }

            if (Input.GetKeyDown(KeyCode.F9))
                ExportSession();
        }

        public string ExportSession()
        {
            if (_session == null) return null;

            _session.duration_sec = (float)Math.Round(Time.time - _startTime, 2);
            IsRecording = false;

            string dir = Path.Combine(Application.persistentDataPath, "telemetry");
            Directory.CreateDirectory(dir);
            string filePath = Path.Combine(dir, $"{_session.session_id}.json");
            string json = JsonUtility.ToJson(_session, true);
            File.WriteAllText(filePath, json);
            LastExportedPath = filePath;
            Debug.Log($"[LUNA Telemetry] Exported session to: {filePath}");
            return filePath;
        }
    }
}
