package notification;
import interfaces.INotificationService;
public class ConsoleNotification implements INotificationService {
    public String send(String message) { return "[CONSOLE] " + message; }
    public String getName() { return "ConsoleNotification"; }
}
