from database.database import get_supabase


def test_supabase_client():
    try:
        supabase = get_supabase()

        response = (
            supabase
            .table("candidates")
            .select("id")
            .limit(1)
            .execute()
        )

        print("Supabase API connection successful!")
        print("Sample data:", response.data)

    except Exception as e:
        print(" Supabase API connection failed:", e)


if __name__ == "__main__":
    test_supabase_client()