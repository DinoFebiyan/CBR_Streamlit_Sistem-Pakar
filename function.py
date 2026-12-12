def hitung_weighted_jaccard(vektor, kasusBaru):
    bobot_cocok = 0.0
    total_gabungan = 0.0

    for i in range(len(vektor)):
        w = float(vektor[i])
        u = int(kasusBaru[i])

        if w > 0 and u == 1:
            bobot_cocok += w
            total_gabungan += w
        elif w > 0 and u == 0:
            total_gabungan += w
        elif w == 0 and u == 1:
            total_gabungan += 0.5

    if total_gabungan == 0:
        return 0.0

    return bobot_cocok / total_gabungan