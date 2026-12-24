package processor;
import interfaces.ITaxCalculator;
import interfaces.IReportGenerator;
import interfaces.IDataExporter;
import interfaces.INotificationService;
import java.util.ArrayList;
import java.util.List;

// DIP: kelas ini bergantung pada abstraksi (interface) dan menerima implementasi via constructor injection.
public class BookingService {
    private final ITaxCalculator taxCalculator;
    private final IReportGenerator reportGenerator;
    private final IDataExporter exporter;
    private final INotificationService notification;

    public BookingService(ITaxCalculator taxCalculator, IReportGenerator reportGenerator,
                          IDataExporter exporter, INotificationService notification) {
        this.taxCalculator = taxCalculator;
        this.reportGenerator = reportGenerator;
        this.exporter = exporter;
        this.notification = notification;
    }

    public List<String> proses(String customer, String pkg, int participants, double price) {
        BookingProcessor processor = new BookingProcessor(taxCalculator);
        double subtotal = processor.calculateSubtotal(participants, price);
        double tax = processor.calculateTax(subtotal);
        double total = processor.calculateTotal(subtotal, tax);
        String report = reportGenerator.generateReport(customer, pkg, participants, subtotal, tax, total);
        System.out.println(report);
        System.out.println("Notifikasi: " + notification.send("Pemesanan " + pkg + " oleh " + customer + " berhasil."));
        List<String> rows = new ArrayList<>();
        rows.add(report);
        return rows;
    }

    public ITaxCalculator getTaxCalculator() { return taxCalculator; }
    public INotificationService getNotification() { return notification; }
    public IDataExporter getExporter() { return exporter; }
}
