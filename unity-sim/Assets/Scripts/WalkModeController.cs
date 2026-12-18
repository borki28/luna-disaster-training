using UnityEngine;

namespace LunaSim
{
    /// <summary>
    /// Simple VR walk-mode style first-person controller using WASD + Mouse + Crouch (C / LeftCtrl).
    /// Designed for quick telemetry collection in the 5 m2 disaster room without requiring a VR headset.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class WalkModeController : MonoBehaviour
    {
        [Header("Movement")]
        public float walkSpeed = 1.8f;
        public float crouchSpeed = 0.9f;
        public float mouseSensitivity = 2.0f;

        [Header("Posture (meters)")]
        public float standingHeight = 1.65f;
        public float crouchingHeight = 0.85f;
        public Transform cameraTransform;

        public bool IsCrouching { get; private set; }
        public float CurrentSpeedMps { get; private set; }
        public float YawDeg => transform.eulerAngles.y;
        public float PitchDeg => _pitch;

        private CharacterController _cc;
        private float _pitch;
        private Vector3 _lastPos;

        private void Awake()
        {
            _cc = GetComponent<CharacterController>();
            if (cameraTransform == null && Camera.main != null)
                cameraTransform = Camera.main.transform;
            _lastPos = transform.position;
        }

        private void Start()
        {
            Cursor.lockState = CursorLockMode.Locked;
            Cursor.visible = false;
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                bool locked = Cursor.lockState == CursorLockMode.Locked;
                Cursor.lockState = locked ? CursorLockMode.None : CursorLockMode.Locked;
                Cursor.visible = locked;
            }

            if (Cursor.lockState == CursorLockMode.Locked)
            {
                float mouseX = Input.GetAxis("Mouse X") * mouseSensitivity;
                float mouseY = Input.GetAxis("Mouse Y") * mouseSensitivity;
                transform.Rotate(Vector3.up * mouseX);
                _pitch = Mathf.Clamp(_pitch - mouseY, -75f, 75f);
                if (cameraTransform != null)
                    cameraTransform.localEulerAngles = new Vector3(_pitch, 0f, 0f);
            }

            // Toggle or hold crouch (C or LeftControl)
            if (Input.GetKeyDown(KeyCode.C))
                IsCrouching = !IsCrouching;
            if (Input.GetKeyDown(KeyCode.LeftControl))
                IsCrouching = true;
            if (Input.GetKeyUp(KeyCode.LeftControl))
                IsCrouching = false;

            float targetHeight = IsCrouching ? crouchingHeight : standingHeight;
            _cc.height = Mathf.Lerp(_cc.height, targetHeight, Time.deltaTime * 10f);
            _cc.center = new Vector3(0f, _cc.height * 0.5f, 0f);
            if (cameraTransform != null)
                cameraTransform.localPosition = new Vector3(0f, _cc.height - 0.1f, 0f);

            float h = Input.GetAxis("Horizontal");
            float v = Input.GetAxis("Vertical");
            Vector3 move = (transform.right * h + transform.forward * v);
            if (move.sqrMagnitude > 1f) move.Normalize();

            float speed = IsCrouching ? crouchSpeed : walkSpeed;
            Vector3 velocity = move * speed + Vector3.down * 9.81f;
            _cc.Move(velocity * Time.deltaTime);

            Vector3 flatDelta = transform.position - _lastPos;
            flatDelta.y = 0f;
            CurrentSpeedMps = Time.deltaTime > 0f ? flatDelta.magnitude / Time.deltaTime : 0f;
            _lastPos = transform.position;
        }
    }
}
