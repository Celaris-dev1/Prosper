public class HealthBar : MonoBehaviour
{
    // ...

    private void Start()
    {
        // Apply design palette
        GetComponent<RectTransform>().anchoredPosition = new Vector2(10, 10);
        GetComponent<RectTransform>().sizeDelta = new Vector2(100, 20);
    }

    // ...
}
```