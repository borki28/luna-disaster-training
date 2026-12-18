using UnityEngine;

namespace LunaSim
{
    /// <summary>
    /// Marks a room prop as interactable via the E key when the player is within range.
    /// </summary>
    public class InteractableObject : MonoBehaviour
    {
        public string displayName = "Object";
        public string actionId = "INTERACT";
        public string zoneName = "center";
        public float interactDistance = 1.6f;
        public bool oneShot = true;

        public bool Used { get; private set; }

        public void ResetState()
        {
            Used = false;
        }

        public bool TryInteract(DisasterScenarioManager manager)
        {
            if (oneShot && Used) return false;
            Used = true;
            manager.OnObjectInteracted(this);
            return true;
        }
    }
}
