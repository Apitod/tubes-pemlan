package processor;
import interfaces.ITaxCalculator;
public class BookingProcessor {
    private final ITaxCalculator taxCalculator;
    public BookingProcessor(ITaxCalculator taxCalculator) { this.taxCalculator = taxCalculator; }
    public double calculateSubtotal(int participants, double pricePerPerson) { return participants * pricePerPerson; }
    public double calculateTax(double subtotal) { return taxCalculator.calculateTax(subtotal); }
    public double calculateTotal(double subtotal, double tax) { return subtotal + tax; }
    public String getTaxName() { return taxCalculator.getName(); }
}
