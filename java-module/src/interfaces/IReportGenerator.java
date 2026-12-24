package interfaces;
public interface IReportGenerator {
    String generateReport(String customer, String packageName, int participants,
                          double subtotal, double tax, double total);
}
