#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace LunaSim.Editor
{
    /// <summary>
    /// One-click scene generator for the 5 m2 (2.24m x 2.24m x 2.6m) disaster simulation room.
    /// Menu: LUNA -> Generate 5m2 Disaster Room Scene
    /// </summary>
    public static class LunaRoomSceneGenerator
    {
        [MenuItem("LUNA/Generate 5m2 Disaster Room Scene")]
        public static void GenerateScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);

            // 5 m2 room dimensions: 2.24m x 2.24m x 2.6m
            const float size = 2.24f;
            const float half = size * 0.5f;
            const float wallH = 2.6f;

            var roomRoot = new GameObject("Room_5m2");

            CreateBox("Floor", new Vector3(0, -0.05f, 0), new Vector3(size, 0.1f, size), new Color(0.65f, 0.62f, 0.58f), roomRoot.transform);
            CreateBox("Ceiling", new Vector3(0, wallH + 0.05f, 0), new Vector3(size, 0.1f, size), new Color(0.9f, 0.9f, 0.9f), roomRoot.transform);

            CreateBox("Wall_North", new Vector3(0, wallH * 0.5f, half), new Vector3(size, wallH, 0.1f), new Color(0.85f, 0.85f, 0.82f), roomRoot.transform);
            CreateBox("Wall_South", new Vector3(0, wallH * 0.5f, -half), new Vector3(size, wallH, 0.1f), new Color(0.85f, 0.85f, 0.82f), roomRoot.transform);
            CreateBox("Wall_East", new Vector3(half, wallH * 0.5f, 0), new Vector3(0.1f, wallH, size), new Color(0.82f, 0.84f, 0.85f), roomRoot.transform);
            CreateBox("Wall_West", new Vector3(-half, wallH * 0.5f, 0), new Vector3(0.1f, wallH, size), new Color(0.82f, 0.84f, 0.85f), roomRoot.transform);

            // Window (hazard in Earthquake)
            var window = CreateBox("Window_Hazard", new Vector3(0.4f, 1.4f, half - 0.06f), new Vector3(0.9f, 0.9f, 0.05f), new Color(0.55f, 0.8f, 0.95f), roomRoot.transform);

            // Sturdy Desk (safe zone in Earthquake)
            var desk = CreateBox("SturdyDesk", new Vector3(-0.7f, 0.38f, 0.55f), new Vector3(0.75f, 0.76f, 0.55f), new Color(0.45f, 0.28f, 0.15f), roomRoot.transform);
            AddInteractable(desk, "Sturdy Desk (Drop-Cover-Hold)", "DROP_COVER_HOLD", "desk_safe_zone");

            // Breaker Box
            var breaker = CreateBox("BreakerBox", new Vector3(half - 0.08f, 1.35f, -0.35f), new Vector3(0.08f, 0.35f, 0.25f), new Color(0.3f, 0.35f, 0.4f), roomRoot.transform);
            AddInteractable(breaker, "Breaker Box (Check Hazards)", "CHECK_HAZARDS", "east_wall");

            // Emergency Go-Bag
            var kit = CreateBox("EmergencyKit", new Vector3(-0.75f, 0.2f, -0.8f), new Vector3(0.32f, 0.4f, 0.22f), new Color(0.85f, 0.2f, 0.15f), roomRoot.transform);
            AddInteractable(kit, "Emergency Go-Bag", "GRAB_EMERGENCY_BAG", "door_side");

            // Fire Alarm Button
            var alarm = CreateBox("FireAlarmButton", new Vector3(0.65f, 1.3f, -half + 0.08f), new Vector3(0.16f, 0.16f, 0.06f), Color.red, roomRoot.transform);
            AddInteractable(alarm, "Fire Alarm Button", "TRIGGER_FIRE_ALARM", "door_side");

            // Fire Extinguisher
            var ext = CreateBox("FireExtinguisher", new Vector3(0.85f, 0.3f, -0.75f), new Vector3(0.18f, 0.6f, 0.18f), new Color(0.8f, 0.08f, 0.08f), roomRoot.transform);
            AddInteractable(ext, "Fire Extinguisher (PASS)", "USE_EXTINGUISHER", "fire_corner");

            // Exit Door
            var door = CreateBox("ExitDoor", new Vector3(0f, 1.05f, -half + 0.07f), new Vector3(0.85f, 2.1f, 0.08f), new Color(0.35f, 0.22f, 0.12f), roomRoot.transform);
            AddInteractable(door, "Exit Door (Evacuate)", "EVACUATE_EXIT", "exit_door");

            // Fire & Smoke visuals (toggled during Fire scenario)
            var fireObj = CreateBox("FireSource", new Vector3(0.75f, 0.2f, 0.75f), new Vector3(0.35f, 0.35f, 0.35f), new Color(1.0f, 0.4f, 0.05f), roomRoot.transform);
            var fireLight = fireObj.AddComponent<Light>();
            fireLight.color = new Color(1f, 0.45f, 0.1f);
            fireLight.range = 4.5f;
            fireLight.intensity = 3.0f;

            var firePs = fireObj.AddComponent<ParticleSystem>();
            var fMain = firePs.main;
            fMain.startColor = new Color(1f, 0.45f, 0.05f, 0.9f);
            fMain.startLifetime = 0.8f;
            fMain.startSpeed = 0.8f;
            fMain.startSize = 0.25f;
            var fShape = firePs.shape;
            fShape.shapeType = ParticleSystemShapeType.Cone;
            fShape.angle = 18f;
            fShape.radius = 0.15f;

            var smokeObj = CreateBox("SmokeLayer", new Vector3(0f, 2.05f, 0f), new Vector3(size - 0.15f, 0.7f, size - 0.15f), new Color(0.22f, 0.22f, 0.25f, 0.5f), roomRoot.transform);
            Object.DestroyImmediate(smokeObj.GetComponent<Collider>());
            var smokePs = smokeObj.AddComponent<ParticleSystem>();
            var sMain = smokePs.main;
            sMain.startColor = new Color(0.2f, 0.2f, 0.22f, 0.55f);
            sMain.startLifetime = 2.5f;
            sMain.startSpeed = 0.15f;
            sMain.startSize = 0.65f;
            var sShape = smokePs.shape;
            sShape.shapeType = ParticleSystemShapeType.Box;
            sShape.scale = new Vector3(size - 0.4f, 0.2f, size - 0.4f);

            // Interior ceiling light so the enclosed 5m2 room is well lit
            var lampObj = new GameObject("RoomCeilingLight");
            lampObj.transform.SetParent(roomRoot.transform);
            lampObj.transform.position = new Vector3(0f, wallH - 0.2f, 0f);
            var lamp = lampObj.AddComponent<Light>();
            lamp.type = LightType.Point;
            lamp.range = 8f;
            lamp.intensity = 2.0f;
            lamp.color = new Color(1f, 0.96f, 0.9f);

            // Player with CharacterController + Camera
            var playerObj = new GameObject("Player_WalkMode");
            playerObj.transform.position = new Vector3(0f, 0.05f, 0f);
            var cc = playerObj.AddComponent<CharacterController>();
            cc.radius = 0.22f;
            cc.height = 1.65f;
            cc.center = new Vector3(0f, 0.825f, 0f);
            var walk = playerObj.AddComponent<WalkModeController>();

            var mainCam = Camera.main;
            if (mainCam == null)
            {
                var camObj = new GameObject("Main Camera");
                mainCam = camObj.AddComponent<Camera>();
                camObj.tag = "MainCamera";
            }
            mainCam.transform.SetParent(playerObj.transform);
            mainCam.transform.localPosition = new Vector3(0f, 1.55f, 0f);
            mainCam.transform.localRotation = Quaternion.identity;
            walk.cameraTransform = mainCam.transform;

            // Manager + TelemetryRecorder
            var managerObj = new GameObject("LUNA_SimulationManager");
            var recorder = managerObj.AddComponent<TelemetryRecorder>();
            recorder.player = walk;
            recorder.hazardAnchor = window.transform;

            var manager = managerObj.AddComponent<DisasterScenarioManager>();
            manager.player = walk;
            manager.recorder = recorder;
            manager.deskSafeAnchor = desk.transform;
            manager.windowHazardAnchor = window.transform;
            manager.fireVisualRoot = fireObj;
            manager.smokeLayerVisual = smokeObj;

            System.IO.Directory.CreateDirectory("Assets/Scenes");
            const string scenePath = "Assets/Scenes/LunaDisasterRoom.unity";
            EditorSceneManager.SaveScene(scene, scenePath);
            Debug.Log($"[LUNA] 5m2 Disaster Room scene generated at {scenePath}");
        }

        private static GameObject CreateBox(string name, Vector3 pos, Vector3 scale, Color color, Transform parent)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent);
            go.transform.position = pos;
            go.transform.localScale = scale;
            var renderer = go.GetComponent<Renderer>();
            if (renderer != null)
            {
                var shader = Shader.Find("Standard") ?? Shader.Find("Universal Render Pipeline/Lit");
                if (shader != null)
                {
                    var mat = new Material(shader);
                    mat.color = color;
                    renderer.sharedMaterial = mat;
                }
            }
            return go;
        }

        private static void AddInteractable(GameObject go, string label, string actionId, string zone)
        {
            var inter = go.AddComponent<InteractableObject>();
            inter.displayName = label;
            inter.actionId = actionId;
            inter.zoneName = zone;
        }
    }
}
#endif
