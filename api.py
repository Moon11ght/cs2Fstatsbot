import asyncio
import aiohttp

async def fetch(session, url):
    async with session.get(url) as resp:
        if resp.status == 200:
            return await resp.json()
        return None

async def calculate_recent_stats(nickname, api_key, recent=20):
    headers = {"Authorization": f"Bearer {api_key}"}
    async with aiohttp.ClientSession(headers=headers) as session:
        player = await fetch(session, f"https://open.faceit.com/data/v4/players?nickname={nickname}")
        if not player: return None
        
        p_id = player.get("player_id")
        cs2 = player.get("games", {}).get("cs2", {})
        elo = cs2.get("faceit_elo", 0)
        lvl = cs2.get("skill_level", 0)

        history = await fetch(session, f"https://open.faceit.com/data/v4/players/{p_id}/history?game=cs2&limit={recent}")
        if not history or not history.get("items"): return None
        
        match_ids = [m["match_id"] for m in history["items"]]
        tasks = [fetch(session, f"https://open.faceit.com/data/v4/matches/{m_id}/stats") for m_id in match_ids]
        all_stats = await asyncio.gather(*tasks)

        res = {"k": 0, "d": 0, "a": 0, "r": 0, "w": 0, "cnt": 0, "hs": 0, "dmg": 0,
               "util": 0, "flash": 0, "sniper": 0, "entry": 0, "pistol": 0, "zeus": 0}
        matches_list = []

        for m_data in all_stats:
            if not m_data or "rounds" not in m_data: continue
            r_data = m_data["rounds"][0]
            m_stats = r_data.get("round_stats", {})
            for team in r_data.get("teams", []):
                for p in team.get("players", []):
                    if p.get("player_id") == p_id:
                        ps = p.get("player_stats", {})
                        pk, pd, pa = int(ps.get("Kills", 0)), int(ps.get("Deaths", 0)), int(ps.get("Assists", 0))
                        p_dmg, p_r = int(ps.get("Damage", 0)), int(m_stats.get("Rounds", 0))
                        
                        res["k"] += pk; res["d"] += pd; res["a"] += pa
                        res["hs"] += int(ps.get("Headshots", 0))
                        res["dmg"] += p_dmg; res["r"] += p_r
                        res["w"] += 1 if ps.get("Result") == "1" else 0
                        res["cnt"] += 1
                        res["util"] += int(ps.get("Utility Damage", 0)); res["flash"] += int(ps.get("Flash Count", 0))
                        res["sniper"] += int(ps.get("Sniper Kills", 0)); res["entry"] += int(ps.get("Entry Wins", 0))
                        res["pistol"] += int(ps.get("Pistol Kills", 0)); res["zeus"] += int(ps.get("Zeus Kills", 0))

                        matches_list.append({
                            "map": m_stats.get("Map"), "score": m_stats.get("Score"),
                            "result": "WIN" if ps.get("Result") == "1" else "LOSE",
                            "k": pk, "d": pd, "kd": ps.get("K/D Ratio"), "kr": ps.get("K/R Ratio"),
                            "adr": round(p_dmg/p_r, 1) if p_r > 0 else 0
                        })
                        break
        return {
            "nickname": nickname, "elo": elo, "lvl": lvl, "matches_cnt": res["cnt"],
            "win_rate": round((res["w"] / res["cnt"]) * 100, 1) if res["cnt"] > 0 else 0,
            "KD": round(res["k"] / max(1, res["d"]), 2),
            "KDA": round((res["k"] + res["a"]) / max(1, res["d"]), 2),
            "HS%": round((res["hs"] / max(1, res["k"])) * 100, 1) if res["k"] > 0 else 0,
            "ADR": round(res["dmg"] / max(1, res["r"]), 1) if res["r"] > 0 else 0,
            "util": f"{res['util']} dmg | ⚡️ Flashes: {res['flash']}",
            "sniper": res["sniper"], "entry": res["entry"], "pistol": res["pistol"], "zeus": res["zeus"],
            "history": matches_list
        }