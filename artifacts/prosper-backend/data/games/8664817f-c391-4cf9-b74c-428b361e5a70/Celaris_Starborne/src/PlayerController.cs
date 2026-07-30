public class PlayerController : MonoBehaviour
{
    // ...

    private void OnDrawGizmos()
    {
        // Add missing node for HUD
        Gizmos.color = Color.yellow;
        Gizmos.DrawWireSphere(transform.position, 0.5f);
    }

    // ...
}