import java.util.List;
import interfaces.*;
import tax.*;
import printer.*;
import storage.*;
import notification.*;
import processor.*;

public class Main {
    public static void main(String[] args) {
        System.out.println("TUGAS FINAL PEMROGRAMAN LANJUTAN - SOLID JAVA MODULE");
        System.out.println("Tema: Sistem Informasi Pariwisata (JelajahNusantara)");

        IReportGenerator printer = new BookingReportPrinter();
        IDataExporter storage = new BookingStorage();
        List<String> allRows = new java.util.ArrayList<>();

        System.out.println("\n=== MATERI 2 & 3: SRP, OCP, LSP, ISP, DIP ===");
        System.out.println("1. DomesticTax + ConsoleNotification (constructor injection)");
        BookingService service1 = new BookingService(
            new DomesticTax(), printer, storage, new ConsoleNotification()
        );
        allRows.addAll(service1.proses("Razan", "Paket Danau Toba 3H2M", 2, 1850000));

        System.out.println("\n2. Ganti implementasi tax ke MemberTax (LSP & OCP) tanpa ubah BookingService");
        BookingService service2 = new BookingService(
            new MemberTax(), printer, storage, new EmailNotification()
        );
        allRows.addAll(service2.proses("Ummul", "Borobudur Sunrise", 3, 950000));

        System.out.println("\n3. Implementasi baru PromoTax (OCP) + ConsoleNotification");
        BookingService service3 = new BookingService(
            new PromoTax(), printer, storage, new ConsoleNotification()
        );
        allRows.addAll(service3.proses("Kelompok 7", "Bromo Adventure", 4, 1250000));

        System.out.println("\n=== MATERI 3: DIP - constructor injection & polymorphism ===");
        System.out.println("Tax service 1: " + service1.getTaxCalculator().getName());
        System.out.println("Notification service 1: " + service1.getNotification().getName());
        System.out.println("Tax service 2: " + service2.getTaxCalculator().getName());
        System.out.println("Notification service 2: " + service2.getNotification().getName());
        System.out.println("Exporter service 2: " + service2.getExporter().getClass().getSimpleName());

        storage.exportData(allRows, "booking_report.csv");
        System.out.println("\nSemua pengujian SOLID selesai.");
    }
}
