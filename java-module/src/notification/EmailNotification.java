package notification;
import interfaces.INotificationService;
public class EmailNotification implements INotificationService {
    public String send(String message) { return "[EMAIL] " + message; }
    public String getName() { return "EmailNotification"; }
}
