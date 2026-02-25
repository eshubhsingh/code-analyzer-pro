public class Main {
    public static void main(String[] args) {
        String password = "secret_password";
        String userInput = "secret_password";
        
        // Issue: Comparing strings using ==
        if (password == userInput) {
            System.out.println("Access granted!");
        }
        
        try {
            int result = 10 / 0;
            System.out.println(result);
        } catch (Exception e) {
            // Issue: Catching general exception
            // Issue: Using System.out.println instead of a logger
            System.out.println("An error occurred: " + e.getMessage());
        }
        
        // TODO: add database connection logic here
    }
}
