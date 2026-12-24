package printer;
import interfaces.IReportGenerator;
public class BookingReportPrinter implements IReportGenerator {
    public String generateReport(String customer, String packageName, int participants,
                                 double subtotal, double tax, double total) {
        return String.format("REPORT | %s | %s | peserta=%d | subtotal=Rp%.0f | pajak=Rp%.0f | total=Rp%.0f",
                customer, packageName, participants, subtotal, tax, total);
    }
}
